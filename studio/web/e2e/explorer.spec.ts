import { test, expect, request as pwRequest } from "@playwright/test";
import * as fs from "node:fs";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

const API = "http://127.0.0.1:8766";
const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, "..", "..", "..");
const SHOTS = path.resolve(HERE, "..", "e2e-shots");
const SUITE = "examples/explorer_demo.robot";

fs.mkdirSync(SHOTS, { recursive: true });
const filePath = (id: string) => path.join(REPO, "tests", id.replace("/", path.sep));

async function session(ctx: Awaited<ReturnType<typeof pwRequest.newContext>>) {
  const { token } = await (await ctx.get(`${API}/api/session`)).json();
  return { "X-OneFlow-Session": token } as Record<string, string>;
}

const ISI = `*** Settings ***
Documentation    Demo explorer.

*** Test Cases ***
Alpha
    [Tags]    smoke
    Log    a

Beta
    [Tags]    paid
    Log    b
`;

test.describe("A5 project & test explorer", () => {
  test.beforeAll(async () => {
    const ctx = await pwRequest.newContext();
    const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
    await ctx.post(`${API}/api/explorer/op`, { headers, data: { project: "examples", op: "delete", rel: "examples/explorer_demo.robot" } });
    await ctx.post(`${API}/api/explorer/op`, { headers, data: { project: "examples", op: "create_suite", rel: "examples/explorer_demo", test_name: "Alpha" } });
    await ctx.put(`${API}/api/tests/${SUITE}/text`, { headers, data: { text: ISI } });
    await ctx.dispose();
  });
  test.afterAll(async () => {
    const ctx = await pwRequest.newContext();
    const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
    await ctx.post(`${API}/api/explorer/op`, { headers, data: { project: "examples", op: "delete", rel: "examples/explorer_demo.robot" } });
    await ctx.dispose();
  });

  test("pohon, pencarian, filter Tag, buka test, dan buat/hapus folder", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Project: examples/ })).toBeVisible();
    await expect(page.locator("header select")).toBeVisible();

    await expect(page.getByRole("button", { name: "examples/explorer_demo.robot", exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "smoke", exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "paid", exact: true })).toBeVisible();

    // filter Tag (OR): pilih "paid" -> Beta tampil, Alpha sembunyi
    await page.getByRole("button", { name: "paid", exact: true }).click();
    await expect(page.getByRole("button", { name: "Beta", exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Alpha", exact: true })).toHaveCount(0);
    await page.getByRole("button", { name: "paid", exact: true }).click();

    // pencarian
    await page.getByPlaceholder("Cari suite").fill("Alpha");
    await expect(page.getByRole("button", { name: "Alpha", exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Beta", exact: true })).toHaveCount(0);
    await page.getByPlaceholder("Cari suite").fill("");
    await page.screenshot({ path: path.join(SHOTS, "explorer.png") });

    // buka sebuah test -> masuk builder
    await page.getByRole("button", { name: "Beta", exact: true }).click();
    await expect(page.getByTestId("kartu").first()).toBeVisible();
    await page.getByRole("button", { name: "← Semua test" }).click();

    // buat folder via UI (prompt), lalu hapus (confirm)
    page.once("dialog", (d) => d.accept("demo_folder"));
    await page.getByRole("button", { name: "+ Folder", exact: true }).click();
    await expect(page.getByText("📁 demo_folder")).toBeVisible();
    await page.screenshot({ path: path.join(SHOTS, "explorer-folder.png") });
    page.once("dialog", (d) => d.accept());
    await page.getByText("📁 demo_folder").locator("xpath=..").getByRole("button", { name: "hapus", exact: true }).click();
    await expect(page.getByText("📁 demo_folder")).toHaveCount(0);
  });
});
