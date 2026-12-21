import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  server: {
    // Same-origin API calls in development, so session cookies behave as in production.
    // Set API_URL if port 8000 is taken by another project.
    proxy: { "/api": loadEnv(mode, ".", "API_").API_URL ?? "http://127.0.0.1:8000" },
  },
  test: { environment: "jsdom", setupFiles: "./src/test-setup.ts" },
}));
