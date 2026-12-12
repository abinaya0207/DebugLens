import { defineConfig } from "vitest/config";
import { loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig(({ mode, command }) => {
  const { VITE_API_URL } = loadEnv(mode, process.cwd(), "VITE_");
  if (command === "build" && VITE_API_URL) {
    const url = new URL(VITE_API_URL);
    if (
      url.protocol !== "https:" ||
      url.origin !== VITE_API_URL.replace(/\/$/, "") ||
      ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname)
    )
      throw Error(
        "Use a public HTTPS API origin without a path for production.",
      );
  }
  return {
    plugins: [react(), tailwindcss()],
    server: { proxy: { "/api": "http://127.0.0.1:8000" } },
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: ["./src/testSetup.ts"],
    },
  };
});
