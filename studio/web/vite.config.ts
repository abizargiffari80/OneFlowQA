import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Tahap B2: prototipe (data mock). Proxy /api disiapkan untuk B3
// (backend FastAPI di 127.0.0.1:8766).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8766",
        changeOrigin: true,
      },
    },
  },
});
