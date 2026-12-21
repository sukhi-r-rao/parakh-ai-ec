/** Journeys A to D and F of specification section 4, with the mock detectors. */

import { expect, test, type Page } from "@playwright/test";
import { fileURLToPath } from "node:url";

const fixture = (name: string) => fileURLToPath(new URL(`../fixtures/${name}`, import.meta.url));

const HEADLINES =
  /Indicators of AI generation detected|No strong indicators detected|Inconclusive/;

let errors: string[] = [];

test.beforeEach(({ page }) => {
  errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
});

async function open(page: Page, tab: string) {
  await page.goto("/analyse");
  await page.getByRole("tab", { name: tab }).click();
  await expect(page.getByRole("button", { name: "Check", exact: true })).toBeDisabled();
}

async function expectResult(page: Page) {
  await expect(page).toHaveURL(/\/results\/an_/, { timeout: 60_000 });
  await expect(page.getByText("Demonstration only.")).toBeVisible();
  await expect(page.getByText("This is an automated assessment")).toBeVisible();
  const scrolls = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  );
  expect(scrolls, "no horizontal scrolling").toBe(false);
}

const assessment = (page: Page) => page.getByRole("region", { name: "Assessment" });

async function remove(page: Page) {
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await page.getByRole("button", { name: "Yes, delete" }).click();
  await expect(page).toHaveURL(/\/analyse$/);
}

test("journey A: check an image, then delete it", async ({ page }) => {
  await open(page, "Photo");
  await page.locator('input[type="file"]').setInputFiles(fixture("image.png"));
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expectResult(page);
  await expect(assessment(page).getByRole("heading")).toContainText(HEADLINES);
  await expect(page.getByAltText("The uploaded image with heatmap")).toBeVisible();
  await expect(page.getByText("mock_image 0.0.0")).toBeVisible();
  const result = page.url();
  await remove(page);
  await page.goto(result);
  await expect(page.getByText("Result not available")).toBeVisible();
  // Asking for a deleted result is expected to log a 404.
  errors = errors.filter((message) => !message.includes("404"));
  expect(errors).toEqual([]);
});

test("journey B: check a voice note", async ({ page }) => {
  await open(page, "Voice note");
  await page.locator('input[type="file"]').setInputFiles(fixture("voice-note.opus"));
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expect(page).toHaveURL(/\/jobs\/jb_/);
  await expectResult(page);
  await expect(page.getByRole("list", { name: "Segment scores" })).toBeVisible();
  await expect(page.getByAltText("Spectrogram")).toBeVisible();
  await expect(page.getByRole("button", { name: "Play" })).toBeVisible();
  await page.getByRole("list", { name: "Segment scores" }).getByRole("button").nth(1).click();
  expect(errors).toEqual([]);
});

test("journey C: family voice check", async ({ page }) => {
  await open(page, "Voice check");
  // A box shows its file once one is chosen, so the next empty box is always the first input.
  const empty = page.locator('input[type="file"]');
  await empty.first().setInputFiles(fixture("reference.wav"));
  await empty.first().setInputFiles(fixture("voice-note.opus"));
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expectResult(page);
  await expect(page.getByRole("region", { name: "Speaker match" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Synthetic speech" })).toBeVisible();
  await expect(page.getByText("Call the person back on a number you already know")).toBeVisible();
  await expect(page.getByRole("button", { name: "Play" })).toHaveCount(2);
  expect(errors).toEqual([]);
});

test("journey D: check a video", async ({ page }) => {
  await open(page, "Video");
  await page.locator('input[type="file"]').setInputFiles(fixture("clip.webm"));
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expectResult(page);
  await expect(page.getByRole("region", { name: "Face manipulation" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Synthetic speech" })).toBeVisible();
  await expect(page.getByAltText(/Frame at/)).toHaveCount(6);
  const video = page.locator("video");
  await expect(video).toBeVisible();
  await page.getByAltText(/Frame at/).last().click();
  await expect
    .poll(() => video.evaluate((element: HTMLVideoElement) => element.currentTime))
    .toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test("journey F: a disguised file is refused with a clear reason", async ({ page }) => {
  await open(page, "Photo");
  await page.locator('input[type="file"]').setInputFiles(fixture("not-an-image.jpg"));
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("do not match");

  await page.getByRole("button", { name: /^Remove / }).click();
  await page.locator('input[type="file"]').setInputFiles(fixture("clip.mp4"));
  await expect(page.getByRole("alert").first()).toContainText("Choose a .jpg");
  await expect(page.getByRole("button", { name: "Check", exact: true })).toBeDisabled();
});

test("pasted text gets a low-reliability result", async ({ page }) => {
  await open(page, "Text");
  await page.getByRole("textbox").fill("message ".repeat(60));
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expectResult(page);
  await expect(page.getByText("AI-text detection is often wrong")).toBeVisible();
});
