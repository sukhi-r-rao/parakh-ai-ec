import { useCallback, useEffect, useState } from "react";

export type Theme = "stone" | "paper";
const KEY = "parakh-theme";

export function storedTheme(): Theme | null {
  try {
    const value = localStorage.getItem(KEY);
    return value === "stone" || value === "paper" ? value : null;
  } catch {
    return null;
  }
}

/** App pages follow the saved choice, else the device setting. */
export function initialTheme(): Theme {
  return (
    storedTheme() ??
    (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "stone" : "paper")
  );
}

/** Applies a theme to the page. `fixed` pages (landing, 404) ignore the saved choice. */
export function useTheme(fixed?: Theme) {
  const [chosen, setChosen] = useState<Theme>(initialTheme);
  const theme = fixed ?? chosen;
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", theme === "stone" ? "#0D0E0C" : "#F4F0E8");
  }, [theme]);
  const toggle = useCallback(() => {
    const next: Theme = chosen === "stone" ? "paper" : "stone";
    setChosen(next);
    try {
      localStorage.setItem(KEY, next);
    } catch {
      /* private mode: the choice lasts until the page closes */
    }
  }, [chosen]);
  return { theme, toggle };
}
