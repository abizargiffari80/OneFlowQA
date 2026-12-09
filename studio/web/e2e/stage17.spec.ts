import { test, expect, request as pwRequest } from "@playwright/test";
import * as fs from "node:fs";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

const API = "http://127.0.0.1:8766";
const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, "..", "..", "..");
const SHOTS = path.resolve(HERE, "..", "e2e-shots");
const ID = "e2e_17.robot";

fs.mkdirSync(SHOTS, { recursive: true });
const filePath = (id: string) => path.join(REPO, "tests", id.replace("/", path.sep));

async function session(ctx: Awaited<ReturnType<typeof pwRequest.newContext>>) {
  const { token } = await (await ctx.get(`${API}/api/session`)).json();
  return { "X-OneFlow-Session": token } as Record<string, string>;
}

test.describe("1.7 kartu lengkap", () => {
  test.beforeAll(async () => {
    const ctx = await pwRequest.newContext();
    const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
    await ctx.post(`${API}/api/tests/create`, { headers, data: { id: ID, template: "kosong" } });
    await ctx.post(`${API}/api/tests/${ID}/kartu`, {
      headers,
      data: {
        test: "Test Baru",
        after_item: -1,
        template: "login-api",
        fields: { url: "@cfg:alamat_server", endpoint: "/auth/login", email: "@cfg:email_uji", password_env: "@cfg:password_uji" },
      },
    });
    // base sengaja diisi hasil langkah (@chip:1) untuk membuktikan dibersihkan
    await ctx.post(`${API}/api/tests/${ID}/kartu`, {
      headers,
      data: { test: "Test Baru", after_item: -1, template: "buka-halaman", fields: { base: "@chip:1", path: "", browser: "" } },
    });
    await ctx.dispose();
  });

  test.afterAll(() => {
    if (fs.existsSync(filePath(ID))) fs.unlinkSync(filePath(ID));
  });

  test("chips dari Environment aktif; secret hanya di kolom password; alamat tidak terisi sendiri", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /e2e_17\.robot/ }).click();
    await expect(page.getByTestId("kartu")).toHaveCount(2);

    // --- Kartu 1: Login ke API ---
    await page.getByTestId("kartu").first().click();
    const aside = page.locator("aside");
    await expect(aside.getByText("Sisipkan variable:").first()).toBeVisible();
    for (const nama of ["alamat_server", "alamat_web", "email_uji", "product_name"]) {
      await expect(aside.getByRole("button", { name: nama, exact: true }).first()).toBeVisible();
    }
    // kunci lama tidak boleh muncul
    const t = await aside.innerText();
    for (const bad of ["Jwt Secret", "Url Secret", "Canary"]) {
      expect(t, `kunci lama "${bad}" bocor`).not.toContain(bad);
    }
    // secret TIDAK boleh jadi chip biasa, TAPI ada di kolom Password
    await expect(aside.getByRole("button", { name: "password_uji", exact: true })).toHaveCount(0);
    const opts = await page.locator("aside select").first().locator("option").allInnerTexts();
    expect(opts).toContain("password_uji");
    await page.screenshot({ path: path.join(SHOTS, "17-login-chips.png") });

    // --- Kartu 2: Buka halaman web ---
    await page.getByTestId("kartu").nth(1).click();
    const baseField = page.locator("aside div.space-y-1").filter({ hasText: "Alamat dasar" }).first();
    await expect(baseField.locator("input")).toHaveValue(""); // kosong sampai dipilih
    const baseChips = await baseField.locator("button").allInnerTexts();
    expect(baseChips).toContain("alamat_web");
    expect(baseChips).not.toContain("Token login (langkah 1)"); // kolom env: tanpa hasil langkah
    await page.screenshot({ path: path.join(SHOTS, "17-buka-halaman.png") });
  });

  test("Environment: kembali di header, SQLite sembunyikan Host/Port/User/Password, kolom English", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /Environment:/ }).click();
    await expect(page.getByRole("heading", { name: "Environment" })).toBeVisible();

    // tombol kembali ada di header atas
    await expect(page.locator("header").getByRole("button", { name: /Home|Back to test/ })).toBeVisible();

    const body = await page.locator("body").innerText();
    const head = page.getByTestId("var-head");
    await expect(head).toContainText(/name/i);
    await expect(head).toContainText(/value/i);
    await expect(head).toContainText(/type/i);
    expect(body).not.toContain("Jadikan environment aktif");

    // Dev contoh = SQLite: Host/Port/User/Password disembunyikan
    await page.getByRole("button", { name: /Dev contoh/ }).first().click();
    await expect(page.getByText("Host", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Password (dari Secret)")).toHaveCount(0);
    await page.screenshot({ path: path.join(SHOTS, "17-db-sqlite.png"), fullPage: true });

    // UAT = PostgreSQL: Host/Port/User/Password muncul, password default kosong
    await page.getByRole("button", { name: /UAT/ }).first().click();
    await expect(page.getByText("Host", { exact: true })).toBeVisible();
    await expect(page.getByText("Port", { exact: true })).toBeVisible();
    await expect(page.getByText("User", { exact: true })).toBeVisible();
    await expect(page.getByText("Password (dari Secret)")).toBeVisible();
    const pwSelect = page.locator("select").filter({ hasText: "pilih variable Secret" });
    await expect(pwSelect).toHaveValue("");
    await page.screenshot({ path: path.join(SHOTS, "17-db-postgres.png"), fullPage: true });
  });

  test("kartu Kirim permintaan API: tab lengkap + isi tersimpan (A4)", async ({ page }) => {
    const id = "e2e_17_api.robot";
    const ctx = await pwRequest.newContext();
    const headers = { ...(await session(ctx)), "Content-Type": "application/json" };
    if (fs.existsSync(filePath(id))) fs.unlinkSync(filePath(id));
    await ctx.post(`${API}/api/tests/create`, { headers, data: { id, template: "kosong" } });
    const cfg = {
      method: "POST",
      url: "@cfg:alamat_server",
      path: "/orders",
      timeout: "15s",
      params: [{ k: "q", v: "x" }],
      headers: [],
      auth: { type: "token" },
      body: { type: "json", text: '{"product":"Buku"}' },
      extract: [{ from: "json.data.id", var: "order_id" }],
      assert: { status: "201", contains: "" },
    };
    await ctx.post(`${API}/api/tests/${id}/kartu`, {
      headers,
      data: { test: "Test Baru", after_item: -1, template: "api-request", fields: { cfg: JSON.stringify(cfg) } },
    });
    await ctx.dispose();

    await page.goto("/");
    await page.getByRole("button", { name: new RegExp("e2e_17_api\\.robot") }).click();
    await page.getByTestId("kartu").first().click();
    for (const t of ["Permintaan", "Params", "Header", "Auth", "Body", "Extract", "Assert Response"]) {
      await expect(page.locator("aside").getByRole("button", { name: t, exact: true })).toBeVisible();
    }
    // tab Params menampilkan baris q
    await page.locator("aside").getByRole("button", { name: "Params", exact: true }).click();
    await expect(page.locator("aside input").first()).toHaveValue("q");
    await page.screenshot({ path: path.join(SHOTS, "17-api-request.png") });

    if (fs.existsSync(filePath(id))) fs.unlinkSync(filePath(id));
  });
});
