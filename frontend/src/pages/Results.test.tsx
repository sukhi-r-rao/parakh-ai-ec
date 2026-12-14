import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import type { AnalysisResult, DetectorResult, Label } from "../api/client";
import { band, LABELS } from "../lib/labels";
import { fileProblem } from "../lib/validate";
import { headline, Report } from "./Results";

function finding(detector: string, label: Label): DetectorResult {
  return {
    detector,
    task: "test",
    label,
    raw_score: 2.31,
    calibrated_probability: 0.91,
    prediction_set: [],
    alpha: 0.05,
    ood_flag: false,
    evidence: [],
    warnings: ["mock_result"],
    model_name: "mock_model",
    model_version: "0.0.0",
  };
}

function result(label: Label, changes: Partial<AnalysisResult> = {}): AnalysisResult {
  return {
    analysis_id: "an_1",
    created_at: "2026-12-14T10:00:00Z",
    modality: "text",
    status: "complete",
    overall: { label, summary: "A summary.", disagreement: false },
    findings: [finding("text", label)],
    provenance: { c2pa: "not_checked", exif_software: null, ai_tool_tags: [], watermark: "x" },
    input: { filename_display: "a.txt", size_bytes: 10, sha256: "0" },
    warning_messages: { mock_result: "Demonstration result." },
    errors: [],
    ...changes,
  };
}

function show(data: AnalysisResult) {
  vi.stubGlobal("fetch", vi.fn());
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <Report result={data} token="t" />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("results", () => {
  const outcomes: Label[] = [
    "indicators_detected",
    "no_strong_indicators",
    "inconclusive",
    "failed",
  ];

  it.each(outcomes)("shows the exact label and disclaimer for %s", (label) => {
    show(result(label));
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain(LABELS[label].text);
    expect(screen.getByText(/This is an automated assessment/)).toBeTruthy();
    expect(screen.getByText(/No model has analysed this file/)).toBeTruthy();
  });

  it("never shows the raw score or a percentage", () => {
    show(result("indicators_detected"));
    expect(document.body.textContent).not.toContain("2.31");
    expect(document.body.textContent).not.toMatch(/\d\s?%/);
  });

  it("caps the strength of text results", () => {
    expect(band(0.99)).toBe("High");
    expect(band(0.99, "text")).toBe("Elevated");
  });

  it("names the part when findings disagree", () => {
    const data = result("indicators_detected", {
      modality: "video",
      overall: { label: "indicators_detected", summary: "s", disagreement: true },
      findings: [
        finding("video_face", "indicators_detected"),
        finding("audio_spoof", "no_strong_indicators"),
      ],
    });
    expect(headline(data).text).toBe("Indicators of AI generation detected in the video");
  });

  it("does not colour a voice check green", () => {
    const data = result("no_strong_indicators", { modality: "voice_check" });
    expect(headline(data).tone).not.toContain("green");
  });

  it("checks files before upload", () => {
    const rule = { extensions: ["png"], max_bytes: 4 };
    expect(fileProblem(new File(["abc"], "a.png"), rule)).toBeNull();
    expect(fileProblem(new File(["abc"], "a.exe"), rule)).toContain(".png");
    expect(fileProblem(new File(["abcdef"], "a.png"), rule)).toContain("larger");
  });
});
