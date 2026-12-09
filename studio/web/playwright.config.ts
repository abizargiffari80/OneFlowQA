import { defineConfig } from "@playwright/test";

// Butir 16 (tahap 1.5): test UI otomatis buka/edit/drag/undo.
// Mengasumsikan backend studio (127.0.0.1:8766) dan web (127.0.0.1:5173)
// SUDAH jalan. Test membuat file latihan via API lalu menghapusnya.
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:5173",
    headless: true,
    screenshot: "only-on-failure",
  },
});
