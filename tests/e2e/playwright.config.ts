import { defineConfig, devices } from "@playwright/test";

// Needs the running stack (`make up`) with a raised ANALYZE_RATE_LIMIT.
// BROWSER_CHANNEL=msedge uses an installed Edge instead of downloading Chromium.
const channel = process.env.BROWSER_CHANNEL;

export default defineConfig({
  testDir: ".",
  timeout: 90_000,
  expect: { timeout: 30_000 },
  workers: 1,
  reporter: "list",
  use: {
    baseURL: process.env.BASE_URL ?? "http://localhost",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], channel } },
    { name: "phone", use: { ...devices["Pixel 7"], viewport: { width: 360, height: 780 }, channel } },
  ],
});
