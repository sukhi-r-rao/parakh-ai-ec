import type { Label } from "../api/client";

/** Exact user-facing strings (specification section 13.6). Icon and text, never colour alone. */
export const LABELS: Record<Label, { text: string; icon: string; tone: string }> = {
  indicators_detected: {
    text: "Indicators of AI generation detected",
    icon: "⚠",
    tone: "border-red-700 bg-red-50 text-red-900",
  },
  no_strong_indicators: {
    text: "No strong indicators detected",
    icon: "✔",
    tone: "border-green-700 bg-green-50 text-green-900",
  },
  inconclusive: {
    text: "Inconclusive",
    icon: "?",
    tone: "border-slate-500 bg-slate-100 text-slate-900",
  },
  failed: {
    text: "Analysis failed",
    icon: "✕",
    tone: "border-slate-500 bg-slate-100 text-slate-900",
  },
  same_speaker: {
    text: "Same speaker likely",
    icon: "≈",
    tone: "border-slate-500 bg-slate-100 text-slate-900",
  },
  different_speaker: {
    text: "Different speaker likely",
    icon: "≠",
    tone: "border-slate-500 bg-slate-100 text-slate-900",
  },
};

export const DETECTOR_NAMES: Record<string, string> = {
  image: "Image",
  audio_spoof: "Synthetic speech",
  speaker_match: "Speaker match",
  video_face: "Face manipulation",
  text: "Text (low reliability)",
};

const BANDS = ["Low", "Lowish", "Uncertain", "Elevated", "High"];

/** A calibrated probability as a word (section 14). Text never goes above "Elevated". */
export function band(probability: number, detector?: string): string {
  const index = Math.min(4, Math.floor(probability * 5));
  return BANDS[detector === "text" ? Math.min(3, index) : index];
}

export const DISCLAIMER =
  "This is an automated assessment based on model-derived indicators. It does not prove who " +
  "created the content, whether it is true, or whether it has been altered. Results can be " +
  "wrong, especially for new AI tools, edited or compressed files. Do not use this result alone " +
  "for legal, academic, employment or financial decisions. Verify important content independently.";

export const TEXT_WARNING =
  "AI-text detection is often wrong, especially for short, edited, translated or non-native " +
  "writing. Never use this result alone to accuse anyone.";

export const VOICE_ADVICE =
  "If the voice matches but synthetic indicators are detected, the voice may be cloned. Call the " +
  "person back on a number you already know.";

export function clock(seconds: number): string {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}
