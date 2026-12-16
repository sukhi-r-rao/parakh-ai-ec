import { CircleCheck, CircleHelp, CircleX, Equal, EqualNot, TriangleAlert } from "lucide-react";
import type { Label } from "../api/client";
import { LABELS } from "../lib/labels";

const ICONS = {
  warn: TriangleAlert,
  clear: CircleCheck,
  unsure: CircleHelp,
  failed: CircleX,
  same: Equal,
  different: EqualNot,
};

/** The fixed status icon for a label (specification 3.4). Always sits beside text. */
export default function StatusIcon({ label, size = 20 }: { label: Label; size?: number }) {
  const Icon = ICONS[LABELS[label].icon];
  return <Icon size={size} strokeWidth={1.5} aria-hidden="true" />;
}

export function StatusPill({ label }: { label: Label }) {
  return (
    <span className={`pill ${LABELS[label].tone}`}>
      <StatusIcon label={label} size={16} />
      {LABELS[label].text}
    </span>
  );
}
