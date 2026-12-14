import { useEffect } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";
import Logo from "./Logo";
import SystemStatus from "./SystemStatus";

const NAV = [
  { to: "/analyse", label: "Analyse" },
  { to: "/history", label: "History" },
  { to: "/about", label: "About" },
  { to: "/privacy", label: "Privacy" },
];

export default function Layout() {
  const { pathname } = useLocation();
  // Braces matter: newer browsers return a Promise from scrollTo, and an effect
  // that returns anything but a function crashes React on the next page change.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-4 py-4">
          <Link to="/" aria-label="Parakh AI home">
            <Logo />
          </Link>
          <nav aria-label="Main">
            <ul className="flex gap-4 text-sm">
              {NAV.map(({ to, label }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    className={({ isActive }) =>
                      isActive
                        ? "font-semibold text-accent underline underline-offset-8"
                        : "text-slate-700 hover:text-slate-950"
                    }
                  >
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap justify-between gap-2 px-4 py-4 text-sm text-slate-600">
          <p>Parakh AI. Know before you trust.</p>
          <SystemStatus />
        </div>
      </footer>
    </div>
  );
}
