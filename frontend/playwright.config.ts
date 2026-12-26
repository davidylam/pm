import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { defineConfig, devices } from "@playwright/test";

// Set E2E_BASE_URL to test an already-running server (for example the Docker
// container on http://localhost:8000). Otherwise Playwright builds the frontend
// and starts the backend on port 3100 with a fresh database.
const externalBaseUrl = process.env.E2E_BASE_URL;
const e2eDataDir = mkdtempSync(join(tmpdir(), "pm-e2e-"));

export default defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  expect: {
    timeout: 10_000,
  },
  use: {
    baseURL: externalBaseUrl ?? "http://127.0.0.1:3100",
    trace: "retain-on-failure",
  },
  webServer: externalBaseUrl
    ? undefined
    : {
        command:
          "npm run build && cd ../backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 3100",
        url: "http://127.0.0.1:3100/api/hello",
        env: { DATA_DIR: e2eDataDir, STATIC_DIR: "../frontend/out" },
        reuseExistingServer: false,
        timeout: 300_000,
      },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
