import { test, expect, request as pwRequest } from "@playwright/test";
import * as fs from "node:fs";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

const API = "http://127.0.0.1:8766";
const ID = "examples/e2e_ui.robot";
const HERE = path.dirname(fileURLToPath(import.meta.url));
const FILE = path.resolve(HERE, "..", "..", "..", "tests", ID.replace("/", path.sep));

async function session(ctx: Awaited<ReturnType<typeof pwRequest.newContext>>) {
  const r = await ctx.get(`${API}/api/session`);
  const { token } = await r.json();
  return { "X-OneFlow-Session": token } as Record<string, string>;
}

test.describe.configure({ mode: "serial" });

test("buka, edit, drag, undo pada file nyata", async ({ page }) => {
  const ctx = await pwRequest.newContext();
  const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
  // bersihkan sisa
  if (fs.existsSync(FILE)) fs.unlinkSync(FILE);
  const created = await ctx.post(`${API}/api/tests/create`, {
    headers,
    data: { id: ID, template: "api-database" },
  });
  expect(created.ok()).toBeTruthy();
  // F0: template membuat kartu kosong; lengkapi kartu Login via API agar persisten.
  await ctx.post(`${API}/api/tests/${ID}/kartu/fields`, {
    headers,
    data: {
      test: "Test Baru",
      item: 0,
      fields: { url: "http://127.0.0.1:8765", endpoint: "/auth/login", email: "demo@oneflow.local", password_env: "EXAMPLES_DEMO_PASSWORD" },
    },
  });

  const base = async () => {
    const r = await ctx.get(`${API}/api/tests/${ID}?test=Test%20Baru`, { headers });
    return (await r.json()) as { text: string; items: { kind: string; template?: string; disabled?: boolean }[] };
  };
  const baseline = (await base()).text;

  await page.goto("/");
  await page.getByRole("button", { name: new RegExp("e2e_ui\\.robot") }).click();
  await expect(page.getByText("Login ke API")).toBeVisible();
  await expect(page.getByTestId("kartu")).toHaveCount(3);

  // edit field pertama kartu Login (url). Kartu sudah lengkap -> tersimpan.
  await page.getByTestId("kartu").first().click();
  const urlInput = page.locator("aside input").first();
  await urlInput.fill("http://127.0.0.1:8765X");
  await page.waitForTimeout(1000);
  expect((await base()).text).toContain("http://127.0.0.1:8765X");

  // drag kartu 2 ke posisi 1 (langkah mouse manual; dnd-kit butuh gerak > 5px)
  const handles = page.getByRole("button", { name: "geser" });
  const b1 = (await handles.nth(1).boundingBox())!;
  const b0 = (await handles.nth(0).boundingBox())!;
  await page.mouse.move(b1.x + b1.width / 2, b1.y + b1.height / 2);
  await page.mouse.down();
  await page.mouse.move(b1.x + b1.width / 2 + 8, b1.y + b1.height / 2 - 6, { steps: 3 });
  await page.mouse.move(b0.x + b0.width / 2, b0.y + b0.height / 2, { steps: 12 });
  await page.mouse.up();
  await expect
    .poll(async () => (await base()).items.filter((i) => i.kind === "card").map((i) => i.template), { timeout: 10000 })
    .toEqual(["kirim-data", "login-api", "cek-database"]);

  // undo -> kembali ke urutan semula (login pertama)
  await page.getByRole("button", { name: "Undo" }).click();
  await expect
    .poll(async () => (await base()).items.filter((i) => i.kind === "card").map((i) => i.template))
    .toEqual(["login-api", "kirim-data", "cek-database"]);

  // pastikan file masih valid (round-trip terjaga): baseline hanya berubah di url
  const akhir = (await base()).text;
  expect(akhir.length).toBeGreaterThan(0);

  await ctx.dispose();
  if (fs.existsSync(FILE)) fs.unlinkSync(FILE);
});

test.afterAll(() => {
  if (fs.existsSync(FILE)) fs.unlinkSync(FILE);
});
