import { test, expect, request as pwRequest } from "@playwright/test";
import * as fs from "node:fs";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

const API = "http://127.0.0.1:8766";
const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, "..", "..", "..");
const SHOTS = path.resolve(HERE, "..", "e2e-shots");
const SCRATCH = "examples/e2e_stage16.robot";

fs.mkdirSync(SHOTS, { recursive: true });
const filePath = (id: string) => path.join(REPO, "tests", id.replace("/", path.sep));

async function session(ctx: Awaited<ReturnType<typeof pwRequest.newContext>>) {
  const { token } = await (await ctx.get(`${API}/api/session`)).json();
  return { "X-OneFlow-Session": token } as Record<string, string>;
}

async function buat(ctx: Awaited<ReturnType<typeof pwRequest.newContext>>, id: string, template: string) {
  const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
  if (fs.existsSync(filePath(id))) fs.unlinkSync(filePath(id));
  const r = await ctx.post(`${API}/api/tests/create`, { headers, data: { id, template } });
  expect(r.ok()).toBeTruthy();
}

// ---------------------------------------------------------------- LAYOUT
test.describe("layout responsif", () => {
  test.beforeAll(async () => {
    const ctx = await pwRequest.newContext();
    await buat(ctx, SCRATCH, "api-database");
    await ctx.dispose();
  });
  test.afterAll(() => {
    if (fs.existsSync(filePath(SCRATCH))) fs.unlinkSync(filePath(SCRATCH));
  });

  for (const width of [1280, 1024, 768, 390]) {
    test(`viewport ${width}px: header utuh, tanpa scroll horizontal`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/");
      await page.getByRole("button", { name: new RegExp("e2e_stage16\\.robot") }).click();
      await expect(page.getByText("Login ke API")).toBeVisible();

      // tanpa scroll horizontal
      const noHScroll = await page.evaluate(
        () => document.scrollingElement!.scrollWidth <= window.innerWidth + 1,
      );
      expect(noHScroll, "ada scroll horizontal").toBeTruthy();

      // semua tombol header di dalam viewport + tidak overlap
      const rects = await page.locator("header button").evaluateAll((els) =>
        els.map((e) => {
          const r = e.getBoundingClientRect();
          return { t: (e.textContent || "").trim(), x: r.x, y: r.y, w: r.width, h: r.height };
        }),
      );
      const W = width;
      for (const r of rects) {
        expect(r.x, `tombol "${r.t}" keluar kiri`).toBeGreaterThanOrEqual(-1);
        expect(r.x + r.w, `tombol "${r.t}" keluar kanan`).toBeLessThanOrEqual(W + 1);
      }
      for (let i = 0; i < rects.length; i++) {
        for (let j = i + 1; j < rects.length; j++) {
          const a = rects[i];
          const b = rects[j];
          const overlap =
            a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
          expect(overlap, `tombol "${a.t}" overlap "${b.t}"`).toBeFalsy();
        }
      }
      await page.screenshot({ path: path.join(SHOTS, `layout-${width}.png`), fullPage: false });
    });
  }
});

// ---------------------------------------------------------------- ALUR PEMULA
test.describe("alur pemula", () => {
  const ID = "examples/e2e_beginner.robot";
  test.afterAll(() => {
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
  });

  test("Mulai kosong -> + -> pilih kartu -> isi -> simpan -> kembali -> buka lagi", async ({ page }) => {
    const ctx = await pwRequest.newContext();
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
    await ctx.dispose();

    await page.goto("/");
    page.once("dialog", (d) => d.accept("e2e_beginner.robot"));
    await page.getByRole("button", { name: /Mulai kosong/ }).click();
    await expect(page.getByText("+ Tambah langkah pertama")).toBeVisible({ timeout: 10000 });

    // tombol + pertama membuka menu kategori
    await page.getByText("+ Tambah langkah pertama").click();
    await expect(page.getByText("Login ke API", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: /Login ke API/ }).first().click();
    await expect(page.getByTestId("kartu")).toHaveCount(1);
    // F0#2: kartu baru berstatus "Perlu diisi"
    await expect(page.getByTestId("kartu").first()).toContainText("Perlu diisi");

    // pilih kartu -> panel terisi; lengkapi semua field wajib
    await page.getByTestId("kartu").first().click();
    const inputs = page.locator("aside input");
    await expect(inputs.first()).toBeVisible();
    await inputs.nth(0).fill("http://127.0.0.1:9999");
    await inputs.nth(1).fill("/auth/login");
    await inputs.nth(2).fill("demo@oneflow.local");
    await page.locator("aside select").first().selectOption({ index: 1 }); // password dari pengaturan project
    await page.waitForTimeout(1200);

    // kembali ke layar awal, lalu buka file lagi
    await page.getByRole("button", { name: "← Semua test" }).click();
    await page.getByRole("button", { name: /e2e_beginner\.robot/ }).click();
    await page.getByTestId("kartu").first().click();
    await expect(page.locator("aside input").first()).toHaveValue("http://127.0.0.1:9999");
    await page.screenshot({ path: path.join(SHOTS, "beginner-final.png") });
  });
});

// ---------------------------------------------------------------- A1: DRAF TIDAK HILANG
test.describe("A1 kartu belum lengkap", () => {
  const ID = "e2e_a1.robot";
  test.afterAll(() => {
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
  });

  test("ketik lambat di kartu 'Perlu diisi' tidak hilang", async ({ page }) => {
    const ctx = await pwRequest.newContext();
    const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
    await ctx.post(`${API}/api/tests/create`, { headers, data: { id: ID, template: "api-database" } });

    await page.goto("/");
    await page.getByRole("button", { name: new RegExp("e2e_a1\\.robot") }).click();
    await expect(page.getByTestId("kartu").first()).toContainText("Perlu diisi");

    await page.getByTestId("kartu").first().click();
    const url = page.locator("aside input").nth(0);
    const endpoint = page.locator("aside input").nth(1);
    await url.click();
    await url.pressSequentially("http://127.0.0.1:7777", { delay: 120 });
    await endpoint.click();
    await endpoint.pressSequentially("/auth/login", { delay: 120 });
    await page.waitForTimeout(1400); // > 1 detik

    // nilai masih ada di kolom
    await expect(url).toHaveValue("http://127.0.0.1:7777");
    await page.screenshot({ path: path.join(SHOTS, "a1-draft-tersimpan.png") });
    // dan tersimpan sebagai draf di file
    const txt = (await (await ctx.get(`${API}/api/tests/${ID}?test=Test%20Baru`, { headers })).json()).text as string;
    expect(txt).toContain("# draf:");
    expect(decodeURIComponent(txt)).toContain("http://127.0.0.1:7777");

    // tetap ada setelah kembali lalu buka lagi
    await page.getByRole("button", { name: "← Semua test" }).click();
    await page.getByRole("button", { name: new RegExp("e2e_a1\\.robot") }).click();
    await page.getByTestId("kartu").first().click();
    await expect(page.locator("aside input").nth(0)).toHaveValue("http://127.0.0.1:7777");

    await ctx.dispose();
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
  });
});

// ---------------------------------------------------------------- FILE TULISAN TANGAN
test.describe("file tulisan tangan", () => {
  test("tidak ada kartu '(baris)' di api_genericity.robot", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /examples\/api_genericity\.robot/ }).click();
    await expect(page.getByTestId("kartu").first()).toBeVisible();
    const body = await page.getByTestId("kanvas").innerText();
    expect(body).not.toContain("(baris)");
    await page.screenshot({ path: path.join(SHOTS, "handwritten-file.png") });
  });
});
