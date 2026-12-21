import { useEffect } from "react";
import { Helmet } from "react-helmet-async";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import { useSession } from "../api/session";
import { DISCLAIMER_SHORT } from "../lib/labels";
import { useTheme } from "../lib/theme";
import ErrorBoundary from "./ErrorBoundary";
import Logo from "./Logo";
import SystemStatus from "./SystemStatus";
import ThemeToggle from "./ThemeToggle";

const NAV = [
  { to: "/analyse", label: "Analyse" },
  { to: "/history", label: "History" },
  { to: "/about", label: "About" },
];

const TITLES: [RegExp, string][] = [
  [/^\/$/, "Deepfake and voice-scam checker"],
  [/^\/analyse/, "Check a file"],
  [/^\/jobs\//, "Checking your file"],
  [/^\/results\//, "Your result"],
  [/^\/history/, "History"],
  [/^\/login/, "Sign in"],
  [/^\/register/, "Create account"],
  [/^\/about/, "How it works"],
  [/^\/privacy/, "Privacy"],
  [/^\/admin/, "Admin"],
];
const PRIVATE = /^\/(results|jobs|history|admin)/;

/** The app shell: a slim bar, the page, and a footer with the short disclaimer. */
export default function Layout() {
  const { pathname } = useLocation();
  const session = useSession();
  // The unknown-route page is always dark.
  const known = TITLES.some(([pattern]) => pattern.test(pathname));
  const { theme, toggle } = useTheme(known ? undefined : "stone");
  // Braces matter: newer browsers return a Promise from scrollTo, and an effect
  // that returns anything but a function crashes React on the next page change.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  const title = TITLES.find(([pattern]) => pattern.test(pathname))?.[1] ?? "Page not found";

  return (
    <div className="flex min-h-screen flex-col">
      <Helmet>
        <title>{`${title} · Parakh AI`}</title>
        {PRIVATE.test(pathname) && <meta name="robots" content="noindex, nofollow" />}
      </Helmet>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <header className="border-b border-line">
        <div className="mx-auto flex h-16 max-w-[1168px] items-center justify-between px-3 md:px-6">
          <Link to="/" aria-label="Parakh AI home">
            <Logo />
          </Link>
          <nav aria-label="Main" className="flex items-center gap-2 text-sm md:gap-7">
            <ul className="flex items-center gap-3 text-ink2 md:gap-7">
              {NAV.map(({ to, label }) => (
                <li key={to} className={to === "/analyse" ? "hidden sm:block" : "hidden md:block"}>
                  <NavLink
                    to={to}
                    className={({ isActive }) =>
                      `inline-flex min-h-11 items-center ${isActive ? "text-ink underline decoration-gold decoration-2 underline-offset-8" : "hover:text-ink"}`
                    }
                  >
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
            <ThemeToggle theme={theme} onToggle={toggle} />
            <Link to="/login" className="btn btn-secondary btn-s">
              {session ? "Account" : "Sign in"}
            </Link>
            {!session && (
              <Link to="/register" className="btn btn-primary btn-s">
                Sign up
              </Link>
            )}
          </nav>
        </div>
      </header>
      <main
        id="content"
        // The landing page runs edge to edge and sets its own widths.
        className={
          pathname === "/" ? "flex-1" : "mx-auto w-full max-w-[1168px] flex-1 px-5 py-8 md:px-6"
        }
      >
        <ErrorBoundary>
          <Outlet context={theme} />
        </ErrorBoundary>
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-[1168px] flex-wrap items-start justify-between gap-4 px-5 py-6 text-sm text-ink2 md:px-6">
          {pathname.startsWith("/results") ? (
            <span />
          ) : (
            <p className="max-w-[62ch]">
              {DISCLAIMER_SHORT}{" "}
              <Link
                to="/about#disclaimer"
                className="text-ink underline decoration-gold underline-offset-4"
              >
                Full disclaimer
              </Link>
            </p>
          )}
          <div className="flex items-center gap-5">
            <Link to="/privacy" className="hover:text-ink">
              Privacy
            </Link>
            <SystemStatus />
          </div>
        </div>
      </footer>
    </div>
  );
}
