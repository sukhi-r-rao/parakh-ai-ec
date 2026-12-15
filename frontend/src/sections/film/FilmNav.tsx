import * as Dialog from "@radix-ui/react-dialog";
import { Menu, Moon, Sun, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router";

const LINKS = [
  ["#problem", "The problem"],
  ["#how", "How it works"],
  ["#research", "Research"],
  ["#telegram", "Telegram"],
] as const;

function Mark() {
  return (
    <svg viewBox="0 0 28 28" width="26" height="26" fill="none" aria-hidden="true">
      <rect x="1" y="1" width="26" height="26" rx="7" stroke="currentColor" strokeWidth="1.5" />
      <path d="M6 20 L22 8" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

/** Top bar. It is drawn in "difference" colours so it reads on both dark and light scenes. */
export default function FilmNav({
  theme,
  onToggleTheme,
}: {
  theme: string;
  onToggleTheme: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [read, setRead] = useState(0);
  useEffect(() => {
    let frame = 0;
    const update = () => {
      frame = 0;
      setRead(window.scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight));
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <header className="fnav">
      <div className="fnav-in">
        <Link to="/" aria-label="Parakh AI home" className="flex items-center gap-3">
          <Mark />
          <span className="serif text-[26px] leading-none">Parakh</span>
        </Link>
        <nav aria-label="Main" className="flex items-center gap-2 min-[900px]:gap-8">
          <ul className="fnav-links">
            {LINKS.map(([to, label]) => (
              <li key={to}>
                <a href={to}>{label}</a>
              </li>
            ))}
            <li>
              <Link to="/privacy">Privacy</Link>
            </li>
          </ul>
          <button
            type="button"
            onClick={onToggleTheme}
            className="fnav-theme"
            aria-label={theme === "stone" ? "Switch to light theme" : "Switch to dark theme"}
          >
            {theme === "stone" ? (
              <Sun size={18} strokeWidth={1.5} />
            ) : (
              <Moon size={18} strokeWidth={1.5} />
            )}
          </button>
          <Link to="/analyse" className="fnav-cta">
            Check a file
          </Link>
          <Dialog.Root open={open} onOpenChange={setOpen}>
            <Dialog.Trigger
              className="grid size-11 place-items-center min-[900px]:hidden"
              aria-label="Open menu"
            >
              <Menu size={24} strokeWidth={1.5} />
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Content
                aria-describedby={undefined}
                className="fixed inset-0 z-[80] flex flex-col bg-[#08090d] px-5 py-5 text-[#f3efe7]"
              >
                <div className="flex items-center justify-between">
                  <Dialog.Title className="sr-only">Menu</Dialog.Title>
                  <span className="serif text-[26px]">Parakh</span>
                  <Dialog.Close className="grid size-11 place-items-center" aria-label="Close menu">
                    <X size={24} strokeWidth={1.5} />
                  </Dialog.Close>
                </div>
                <ul className="mt-14 space-y-1">
                  {[...LINKS, ["/analyse", "Check a file"] as const].map(([to, label], i) => (
                    <li key={label} className="overflow-hidden">
                      <div
                        className="serif text-[52px] leading-[1.12]"
                        style={{ animation: `rise 700ms var(--ease-out) ${i * 90}ms both` }}
                      >
                        {to.startsWith("#") ? (
                          <a href={to} onClick={() => setOpen(false)}>
                            {label}
                          </a>
                        ) : (
                          <Link to={to} onClick={() => setOpen(false)}>
                            {label}
                          </Link>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </nav>
      </div>
      <div className="fbar" style={{ "--read": read } as React.CSSProperties} aria-hidden="true" />
    </header>
  );
}
