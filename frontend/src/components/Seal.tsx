import type { Label } from "../api/client";
import { LABELS } from "../lib/labels";
import StatusIcon from "./StatusIcon";

const ARC: Record<Label, number> = {
  indicators_detected: 0.78,
  no_strong_indicators: 1,
  inconclusive: 0.38,
  failed: 0,
  same_speaker: 0.9,
  different_speaker: 0.45,
};

/** The result seal: a ring that fills to show the outcome, in the outcome's colour. */
export default function Seal({ label }: { label: Label }) {
  const info = LABELS[label];
  const length = 2 * Math.PI * 70;
  const filled = ARC[label] * length;
  const gap = label === "indicators_detected";
  return (
    <div
      className="relative mx-auto aspect-square w-full max-w-[260px]"
      role="img"
      aria-label={info.text}
    >
      <svg viewBox="0 0 180 180" className="size-full -rotate-90" aria-hidden="true">
        <circle cx="90" cy="90" r="70" fill="none" stroke="var(--line)" strokeWidth="2" />
        <circle
          cx="90"
          cy="90"
          r="70"
          fill="none"
          stroke="currentColor"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={
            gap
              ? `${filled * 0.46} ${length * 0.05} ${filled * 0.54} ${length}`
              : `${filled} ${length}`
          }
          className={info.tone}
        />
        <circle
          cx="90"
          cy="90"
          r="56"
          fill="none"
          stroke="var(--line)"
          strokeWidth="1"
          strokeDasharray="2 6"
        />
      </svg>
      <span className={`absolute inset-0 grid place-items-center ${info.tone}`}>
        <StatusIcon label={label} size={52} />
      </span>
    </div>
  );
}
