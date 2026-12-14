/** Wordmark with a touchstone-and-check mark. */
export default function Logo() {
  return (
    <span className="flex items-center gap-2 text-lg font-semibold">
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="#1f2933" />
        <path
          d="M8 17l5 5 11-12"
          fill="none"
          stroke="#e8b931"
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      Parakh AI
    </span>
  );
}
