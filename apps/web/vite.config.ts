/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the API runs on :8100 (see stainless_csm.api.main) and Vite proxies /api, /login and /logout to it.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: Object.fromEntries(
      ["/api", "/login", "/logout"].map((path) => [path, process.env.API_URL ?? "http://127.0.0.1:8100"]),
    ),
  },
  build: { chunkSizeWarningLimit: 5000 },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    // legacy tab UI, replaced by the workspace (docs/ui-build-plan.md); these tests are deleted with the old App in UI M1
    exclude: [
      "**/node_modules/**",
      "src/App.bending.test.tsx",
      "src/App.compression.test.tsx",
      "src/App.dock.test.tsx",
      "src/App.example.test.tsx",
      "src/App.geometry.test.tsx",
      "src/App.help.test.tsx",
      "src/App.stage.test.tsx",
      "src/App.test.tsx",
    ],
  },
});
