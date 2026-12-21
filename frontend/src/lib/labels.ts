import type { Label } from "../api/client";

/** Exact user-facing strings (specification section 13.6). Icon and text, never colour alone. */
export const LABELS: Record<
  Label,
  {
    text: string;
    icon: "warn" | "clear" | "unsure" | "failed" | "same" | "different";
    tone: string;
  }
> = {
  indicators_detected: {
    text: "Indicators of AI generation detected",
    icon: "warn",
    tone: "text-ind",
  },
  no_strong_indicators: {
    text: "No strong indicators detected",
    icon: "clear",
    tone: "text-clear",
  },
  inconclusive: { text: "Inconclusive", icon: "unsure", tone: "text-incon" },
  failed: { text: "Analysis failed", icon: "failed", tone: "text-fail" },
  same_speaker: { text: "Same speaker likely", icon: "same", tone: "text-incon" },
  different_speaker: { text: "Different speaker likely", icon: "different", tone: "text-incon" },
};

export const DETECTOR_NAMES: Record<string, string> = {
  image: "Image",
  audio_spoof: "Synthetic speech",
  speaker_match: "Speaker match",
  video_face: "Face manipulation",
  video_frames: "AI-generated frames",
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

/** The first two sentences of the disclaimer, word for word. */
export const DISCLAIMER_SHORT = DISCLAIMER.split(". ").slice(0, 2).join(". ") + ".";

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
