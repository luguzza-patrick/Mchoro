import { expect, test, type Page } from "@playwright/test";

const DEMO_EMAIL = "demo@reportify.dev";
const PROJECT_NAME = "Reportify architecture";

/**
 * The app has no login form yet: its HTTP adapter signs in the seeded demo
 * account on first use. This test still exercises login end-to-end by waiting
 * for that real `/auth/login` request and checking the returned demo user.
 */
async function loginThroughTheApp(page: Page): Promise<void> {
  const loginResponse = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" &&
      new URL(response.url()).pathname === "/api/v1/auth/login",
  );

  await page.goto("/projects");

  const response = await loginResponse;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.access_token).toBeTruthy();
  expect(body.user.email).toBe(DEMO_EMAIL);
}

async function dragBetweenHandles(
  page: Page,
  sourceLabel: string,
  targetLabel: string,
): Promise<{ sourceCenter: { x: number; y: number }; targetCenter: { x: number; y: number } }> {
  const source = page.locator(".react-flow__node").filter({ hasText: sourceLabel });
  const target = page.locator(".react-flow__node").filter({ hasText: targetLabel });
  await expect(source).toHaveCount(1);
  await expect(target).toHaveCount(1);
  await source.hover();

  const sourceHandle = source.locator(".react-flow__handle-right");
  const targetHandle = target.locator(".react-flow__handle-left");
  const sourceBox = await sourceHandle.boundingBox();
  const targetBox = await targetHandle.boundingBox();
  expect(sourceBox, `${sourceLabel} should expose a right handle`).not.toBeNull();
  expect(targetBox, `${targetLabel} should expose a left handle`).not.toBeNull();

  const sourceCenter = {
    x: sourceBox!.x + sourceBox!.width / 2,
    y: sourceBox!.y + sourceBox!.height / 2,
  };
  const targetCenter = {
    x: targetBox!.x + targetBox!.width / 2,
    y: targetBox!.y + targetBox!.height / 2,
  };

  await page.mouse.move(sourceCenter.x, sourceCenter.y);
  await page.mouse.down();
  await page.mouse.move(sourceCenter.x + 20, sourceCenter.y, { steps: 5 });
  await page.mouse.move(targetCenter.x, targetCenter.y, { steps: 20 });
  await page.mouse.up();

  return { sourceCenter, targetCenter };
}

async function connectNodes(
  page: Page,
  sourceLabel: string,
  targetLabel: string,
  edgeLabel: string,
): Promise<void> {
  const { sourceCenter, targetCenter } = await dragBetweenHandles(page, sourceLabel, targetLabel);
  await page.waitForTimeout(200);

  // Select the new connection at its midpoint so the inspector shows the
  // connection label field, then name the data flow.
  await page.mouse.click(
    (sourceCenter.x + targetCenter.x) / 2,
    (sourceCenter.y + targetCenter.y) / 2,
  );
  await page.getByLabel("Connection label").fill(edgeLabel);
}

test.describe("architecture diagram", () => {
  test("logs in, builds, saves, and reopens the Reportify architecture", async ({ page }) => {
    await loginThroughTheApp(page);

    await expect(page.getByRole("heading", { name: "My diagrams" })).toBeVisible();

    // "New diagram" on the dashboard asks for a name with a native prompt.
    const newDiagram = page
      .locator(".dashboard-content")
      .getByRole("button", { name: "New diagram" });
    page.once("dialog", (dialog) => dialog.accept(PROJECT_NAME));
    await newDiagram.click();

    await expect(page).toHaveURL(/\?project=/);
    await expect(page.locator(".canvas-title h1")).toHaveText(PROJECT_NAME);

    // Add one node per architectural tier. The inspector positions each node
    // so they do not overlap before we add connections.
    const nodes = [
      { addButton: "Add Browser", label: "Browser · React SPA", x: "80" },
      { addButton: "Add Server", label: "FastAPI backend", x: "400" },
      { addButton: "Add Database", label: "PostgreSQL", x: "720" },
    ];

    for (const node of nodes) {
      await page.getByTitle(node.addButton).click();
      await page.getByLabel("Label", { exact: true }).fill(node.label);
      await page.getByLabel("x", { exact: true }).fill(node.x);
      await page.getByLabel("y", { exact: true }).fill("220");
    }

    await page.getByRole("button", { name: "Fit to screen" }).click();
    await expect(page.locator(".react-flow__node .node-title")).toHaveText([
      "Browser · React SPA",
      "FastAPI backend",
      "PostgreSQL",
    ]);

    await connectNodes(page, "Browser · React SPA", "FastAPI backend", "REST /api/v1");
    await expect(page.locator(".react-flow__edge")).toHaveCount(1);

    await connectNodes(page, "FastAPI backend", "PostgreSQL", "SQLAlchemy");
    await expect(page.locator(".react-flow__edge")).toHaveCount(2);

    // Wait for the debounced autosave of the final connection label.
    const saveResponse = page.waitForResponse(
      (response) =>
        response.request().method() === "PUT" &&
        new URL(response.url()).pathname.endsWith("/document") &&
        response.ok(),
    );
    await saveResponse;
    await expect(page.getByText("Saved", { exact: true })).toBeVisible();

    // Reloading proves the diagram round-tripped through FastAPI + PostgreSQL,
    // not just React in-memory state.
    const projectURL = page.url();
    await page.reload();

    await expect(page).toHaveURL(projectURL);
    await expect(page.locator(".canvas-title h1")).toHaveText(PROJECT_NAME);
    await expect(page.locator(".react-flow__node .node-title")).toHaveText([
      "Browser · React SPA",
      "FastAPI backend",
      "PostgreSQL",
    ]);
    await expect(page.locator(".react-flow__edge")).toHaveCount(2);
    await expect(
      page.locator(".react-flow__edge").filter({ hasText: "REST /api/v1" }),
    ).toHaveCount(1);
    await expect(
      page.locator(".react-flow__edge").filter({ hasText: "SQLAlchemy" }),
    ).toHaveCount(1);
  });
});
