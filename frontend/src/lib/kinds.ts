import { AudioLines, FileText, Image as ImageIcon, UserRoundCheck, Video } from "lucide-react";
import type { Label } from "../api/client";

/** The five kinds of check, with the words and icon used everywhere in the app. */
export const KINDS = {
  audio: { label: "Voice note", icon: AudioLines },
  voice_check: { label: "Voice check", icon: UserRoundCheck },
  image: { label: "Photo", icon: ImageIcon },
  video: { label: "Video", icon: Video },
  text: { label: "Text", icon: FileText },
} as const;

export const kindOf = (modality: string) =>
  KINDS[modality as keyof typeof KINDS] ?? { label: modality, icon: FileText };

/** The colour dot for a result: the label's colour, never colour alone (text sits beside it). */
export const DOT: Record<string, string> = {
  indicators_detected: "bg-ind",
  no_strong_indicators: "bg-clear",
  inconclusive: "bg-incon",
  failed: "bg-fail",
  same_speaker: "bg-incon",
  different_speaker: "bg-incon",
};

export function dotFor(label: Label | null | undefined): string {
  return label ? (DOT[label] ?? "bg-incon") : "bg-gold animate-pulse";
}

/** "Today", "Yesterday", "Previous 7 days" or "Earlier", for grouping a list by date. */
export function dayGroup(when: Date | number, now = new Date()): string {
  const start = (value: Date) => new Date(value.getFullYear(), value.getMonth(), value.getDate());
  const days = Math.round((+start(now) - +start(new Date(when))) / 86_400_000);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days <= 7) return "Previous 7 days";
  return "Earlier";
}
