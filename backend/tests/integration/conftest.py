"""Fixtures for integration tests that run against the real Compose stack.

The suite is opt-in (`pytest --integration`) because it builds the application
image, starts PostgreSQL, and binds a host port. Each run gets its own Compose
project name, Docker image, host port, and (most importantly) PostgreSQL volume
so it cannot touch an existing ``reportify-postgres`` volume or a developer's
running stack.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest

from .helpers import DEMO_EMAIL, DEMO_PASSWORD, TEST_PASSWORD, unique_email

REPO_ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILE = REPO_ROOT / "docker-compose.yaml"
OVERRIDE_FILE_NAME = "docker-compose.integration.yaml"

# First runs build the frontend and Python image, which can take a while.
UP_TIMEOUT_SECONDS = float(os.getenv("REPORTIFY_IT_UP_TIMEOUT", "900"))
READY_TIMEOUT_SECONDS = float(os.getenv("REPORTIFY_IT_READY_TIMEOUT", "180"))


@dataclass(frozen=True)
class TestUser:
    """A registered account plus the headers needed to act as that account."""

    email: str
    password: str
    token: str
    user: dict[str, Any]

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


@dataclass
class ComposeStack:
    """Small wrapper around ``docker compose`` for one isolated test project."""

    project_name: str
    image_name: str
    volume_name: str
    host_port: int
    postgres_user: str
    postgres_password: str
    postgres_db: str
    override_path: Path
    env: dict[str, str] = field(default_factory=dict)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.host_port}"

    @property
    def compose(self) -> list[str]:
        return [
            "docker",
            "compose",
            "--project-name",
            self.project_name,
            "--project-directory",
            str(REPO_ROOT),
            "-f",
            str(COMPOSE_FILE),
            "-f",
            str(self.override_path),
        ]

    # ------------------------------------------------------------------ process

    def run(
        self,
        *args: str,
        timeout: float | None = None,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        command = [*self.compose, *args]
        environment = {**os.environ, **self.env}
        completed = subprocess.run(
            command,
            cwd=REPO_ROOT,
            env=environment,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        if check and completed.returncode != 0:
            raise RuntimeError(
                f"Command failed ({completed.returncode}): {' '.join(command)}\n"
                f"stdout:\n{completed.stdout}\n"
                f"stderr:\n{completed.stderr}"
            )
        return completed

    # --------------------------------------------------------------- lifecycle

    def up(self, *, build: bool = True) -> None:
        args = ["up", "-d"]
        if build:
            args.append("--build")
        self.run(*args, timeout=UP_TIMEOUT_SECONDS)

    def down(self, *, remove_volumes: bool) -> None:
        args = ["down", "--remove-orphans"]
        if remove_volumes:
            args.append("-v")
        self.run(*args, timeout=120, check=False)

    def restart_app(self) -> None:
        self.run("restart", "app", timeout=120)
        self.wait_ready()

    def remove_image(self) -> None:
        subprocess.run(
            ["docker", "image", "rm", "-f", self.image_name],
            text=True,
            capture_output=True,
            check=False,
        )

    # ------------------------------------------------------------------ probes

    def ps(self) -> list[dict[str, Any]]:
        output = self.run("ps", "--format", "json", timeout=60).stdout.strip()
        if not output:
            return []

        try:
            parsed = json.loads(output)
        except json.JSONDecodeError:
            parsed = None

        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict):
            return [parsed]

        return [json.loads(line) for line in output.splitlines() if line.strip()]

    def services_are_healthy(self) -> bool:
        services = {item.get("Service"): item for item in self.ps()}
        expected = {"app", "db"}
        if not expected.issubset(services):
            return False
        return all(services[name].get("State") == "running" for name in expected) and all(
            services[name].get("Health") == "healthy" for name in expected
        )

    def wait_ready(self, timeout: float = READY_TIMEOUT_SECONDS) -> None:
        deadline = time.monotonic() + timeout
        last_problem = "no response yet"

        while time.monotonic() < deadline:
            try:
                response = httpx.get(f"{self.base_url}/health", timeout=3)
                if response.status_code == 200 and response.json() == {"status": "ok"}:
                    if self.services_are_healthy():
                        return
                    last_problem = "HTTP is up but containers are not healthy yet"
                else:
                    last_problem = f"HTTP {response.status_code}: {response.text[:200]}"
            except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
                last_problem = repr(exc)
            time.sleep(1)

        logs = self.run("logs", "--no-color", "--tail", "150", check=False).stdout
        status = self.run("ps", "--format", "json", check=False).stdout
        raise TimeoutError(
            f"Compose stack did not become ready at {self.base_url} within {timeout}s.\n"
            f"Last problem: {last_problem}\n"
            f"docker compose ps:\n{status}\n"
            f"docker compose logs:\n{logs}"
        )

    # ------------------------------------------------------------- inspection

    def exec_app(self, *command: str) -> str:
        return self.run("exec", "-T", "app", *command, timeout=60).stdout

    def db_query(self, sql: str) -> str:
        return self.run(
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            self.postgres_user,
            "-d",
            self.postgres_db,
            "-tAc",
            sql,
            timeout=60,
        ).stdout.strip()


def _free_tcp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _docker_is_available() -> tuple[bool, str]:
    if shutil.which("docker") is None:
        return False, "docker executable not found"

    try:
        info = subprocess.run(
            ["docker", "info"],
            text=True,
            capture_output=True,
            timeout=15,
        )
        compose = subprocess.run(
            ["docker", "compose", "version"],
            text=True,
            capture_output=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, repr(exc)

    if info.returncode != 0:
        return False, f"docker daemon unavailable: {info.stderr.strip()}"
    if compose.returncode != 0:
        return False, f"docker compose unavailable: {compose.stderr.strip()}"
    return True, ""


@pytest.fixture(scope="session")
def compose_stack(tmp_path_factory: pytest.TempPathFactory) -> Iterator[ComposeStack]:
    available, reason = _docker_is_available()
    if not available:
        pytest.skip(f"Docker Compose integration tests need Docker: {reason}")

    run_id = uuid.uuid4().hex[:8]
    project_name = f"reportify-it-{run_id}"
    image_name = f"reportify-it:{run_id}"
    volume_name = f"reportify-it-{run_id}-postgres"
    postgres_user = f"reportify_it_{run_id}"
    postgres_password = f"it-password-{run_id}"
    postgres_db = f"reportify_it_{run_id}"
    host_port = _free_tcp_port()

    temp_dir = tmp_path_factory.mktemp(f"compose-{run_id}")
    override_path = temp_dir / OVERRIDE_FILE_NAME
    override_path.write_text(
        "\n".join(
            [
                "# Generated by the integration suite: isolate image, volume, and port.",
                "services:",
                "  app:",
                f"    image: {image_name}",
                "volumes:",
                "  reportify-postgres:",
                f"    name: {volume_name}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    stack = ComposeStack(
        project_name=project_name,
        image_name=image_name,
        volume_name=volume_name,
        host_port=host_port,
        postgres_user=postgres_user,
        postgres_password=postgres_password,
        postgres_db=postgres_db,
        override_path=override_path,
        env={
            "REPORTIFY_PORT": str(host_port),
            "REPORTIFY_SECRET_KEY": f"integration-secret-{run_id}-do-not-use-in-production",
            "POSTGRES_USER": postgres_user,
            "POSTGRES_PASSWORD": postgres_password,
            "POSTGRES_DB": postgres_db,
        },
    )

    try:
        stack.up()
        stack.wait_ready()
        yield stack
    finally:
        stack.down(remove_volumes=True)
        stack.remove_image()


@pytest.fixture(scope="session")
def api(compose_stack: ComposeStack) -> Iterator[httpx.Client]:
    with httpx.Client(base_url=compose_stack.base_url, timeout=30.0) as client:
        yield client


@pytest.fixture(scope="session")
def demo_token(api: httpx.Client) -> str:
    response = api.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def demo_headers(demo_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {demo_token}"}


@pytest.fixture
def register_user(api: httpx.Client):
    """Factory that registers a fresh account for the current test."""

    def _register(
        *,
        email: str | None = None,
        password: str = TEST_PASSWORD,
        name: str = "Integration User",
    ) -> TestUser:
        email = email or unique_email()
        response = api.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "name": name},
        )
        assert response.status_code == 201, response.text
        body = response.json()
        return TestUser(
            email=email,
            password=password,
            token=body["access_token"],
            user=body["user"],
        )

    return _register
