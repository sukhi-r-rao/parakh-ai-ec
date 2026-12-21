import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

/** What is missing, then what to do next. */
export default function EmptyState({
  icon: Icon,
  title,
  body,
  children,
  page,
}: {
  icon: LucideIcon;
  title: string;
  body: string;
  children?: ReactNode;
  /** True when this fills the whole page, so the title is its heading 1. */
  page?: boolean;
}) {
  const Heading = page ? "h1" : "h2";
  return (
    <div className="flex flex-col items-center px-6 py-16 text-center">
      <span className="grid size-14 place-items-center rounded-2xl border border-line bg-sunken text-ink2">
        <Icon size={26} strokeWidth={1.5} aria-hidden="true" />
      </span>
      <Heading className="mt-5 text-lg font-semibold tracking-tight">{title}</Heading>
      <p className="mt-2 max-w-sm text-sm leading-relaxed text-ink2">{body}</p>
      {children && <div className="mt-6 flex flex-wrap justify-center gap-3">{children}</div>}
    </div>
  );
}
