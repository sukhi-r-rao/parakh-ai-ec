/** Wordmark "Parakh" with "AI" in small mono, plus the touchstone-and-streak mark. */
export function Mark({ className = "size-[30px]" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <rect x="2" y="6" width="28" height="20" rx="5" fill="#161714" stroke="#4a4b43" />
      <path
        d="M8 21C13 17 18 13 24 10.5"
        stroke="#d4a93a"
        strokeWidth="2.6"
        fill="none"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function Logo({ variant = "full" }: { variant?: "full" | "mark" }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <Mark />
      {variant === "full" && (
        <>
          <span className="serif text-[28px] leading-none">Parakh</span>
          <span className="mono -ml-1 text-[11px] tracking-[0.14em] text-ink2">AI</span>
        </>
      )}
    </span>
  );
}
