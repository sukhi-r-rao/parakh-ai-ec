import { useCallback, useEffect, useMemo, useState } from "react";
import { Helmet } from "react-helmet-async";
import { detectTier } from "../lib/device";
import { type Theme, storedTheme } from "../lib/theme";
import Film from "../sections/film/Film";

export default function Landing() {
  // Light is the default here. A saved choice (the toggle) wins.
  const [theme, setTheme] = useState<Theme>(() => storedTheme() ?? "paper");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", theme === "stone" ? "#08090d" : "#f1ece2");
  }, [theme]);
  const toggle = useCallback(() => {
    setTheme((current) => {
      const next: Theme = current === "stone" ? "paper" : "stone";
      try {
        localStorage.setItem("parakh-theme", next);
      } catch {
        /* private mode */
      }
      return next;
    });
  }, []);
  const tier = useMemo(() => detectTier(), []);
  return (
    <>
      <Helmet>
        <title>Parakh AI · Deepfake and voice-scam checker</title>
      </Helmet>
      <a className="skip-link" href="#close">
        Skip to the checker
      </a>
      <main id="content">
        <Film tier={tier} theme={theme} onToggleTheme={toggle} />
      </main>
    </>
  );
}
