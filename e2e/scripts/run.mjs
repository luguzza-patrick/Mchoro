/**
 * Runs Playwright against a fresh throwaway Compose stack.
 *
 * The wrapper allocates a free host port and a unique Compose project name, then
 * passes both to Playwright through the environment. That way config, global
 * setup, teardown, and workers all agree on the same isolated stack.
 *
 * Examples:
 *   npm test
 *   npm run test:headed
 *   E2E_BASE_URL=http://127.0.0.1:8091 E2E_SKIP_COMPOSE=1 npx playwright test
 */

import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createRequire } from "node:module";
import { createServer } from "node:net";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const e2eRoot = resolve(here, "..");
const require = createRequire(import.meta.url);

function freePort() {
  return new Promise((resolvePromise, reject) => {
    const server = createServer();
    server.unref();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const address = server.address();
      const port = typeof address === "object" && address ? address.port : 8091;
      server.close(() => resolvePromise(port));
    });
  });
}

const existingBaseURL = process.env.E2E_BASE_URL;
const port = existingBaseURL ? null : await freePort();
const runId = randomBytes(5).toString("hex");

const env = {
  ...process.env,
  E2E_RUN_ID: process.env.E2E_RUN_ID ?? runId,
  ...(existingBaseURL
    ? { E2E_BASE_URL: existingBaseURL, E2E_SKIP_COMPOSE: "1" }
    : { E2E_BASE_URL: `http://127.0.0.1:${port}` }),
};

const cli = require.resolve("@playwright/test/cli");
const child = spawn(
  process.execPath,
  [cli, "test", ...process.argv.slice(2)],
  { cwd: e2eRoot, env, stdio: "inherit" },
);
child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 1);
});
