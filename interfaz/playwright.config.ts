import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  use: {
    channel: "msedge",
    headless: true,
    viewport: { width: 1280, height: 800 },
  },
  projects: [
    {
      name: "a11y",
      testMatch: /a11y\.spec\.ts/,
    },
    {
      name: "e2e",
      testMatch:
        /(e2e|decidir_zonas|procedencia|grilla|sindato|etiquetas|jerga|cajas|graficos|revision_g27)\.spec\.ts/,
    },
    {
      name: "visual",
      testMatch: /visual\.spec\.ts/,
    },
    {
      name: "readme",
      testMatch: /capturas_readme\.spec\.ts/,
    },
  ],
});
