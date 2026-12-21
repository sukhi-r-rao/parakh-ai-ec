import { useCallback, useState, type ReactNode } from "react";
import ErrorBoundary from "../../components/ErrorBoundary";
import type { Tier } from "../../lib/device";
import { TierContext } from "./shared";
import "./film.css";
import { type FilmProgress, useFilm } from "./motion";
import FilmNav from "./FilmNav";
import Answers from "./scenes/Answers";
import Close from "./scenes/Close";
import Doubt from "./scenes/Doubt";
import Family from "./scenes/Family";
import Hero from "./scenes/Hero";
import How from "./scenes/How";
import Kinds from "./scenes/Kinds";
import Research from "./scenes/Research";
import Telegram from "./scenes/Telegram";

interface SceneDef {
  id: string;
  name: string;
  len: number;
  theme: "stone" | "paper";
  enter: "iris" | "arch" | "none";
  node: (progress: FilmProgress, tier: Tier, dark: boolean) => ReactNode;
}

const SCENES: SceneDef[] = [
  {
    id: "top",
    name: "Parakh",
    len: 1.1,
    theme: "paper",
    enter: "none",
    node: (p, t, d) => <Hero progress={p} tier={t} dark={d} />,
  },
  {
    id: "problem",
    name: "The problem",
    len: 2.2,
    theme: "paper",
    enter: "iris",
    node: () => <Doubt />,
  },
  { id: "how", name: "How it works", len: 3, theme: "stone", enter: "iris", node: () => <How /> },
  {
    id: "kinds",
    name: "What it checks",
    len: 3.4,
    theme: "paper",
    enter: "arch",
    node: () => <Kinds />,
  },
  {
    id: "family",
    name: "Family voice check",
    len: 2,
    theme: "stone",
    enter: "iris",
    node: () => <Family />,
  },
  {
    id: "answers",
    name: "Honest by design",
    len: 2.6,
    theme: "paper",
    enter: "arch",
    node: () => <Answers />,
  },
  {
    id: "research",
    name: "Built for India",
    len: 2.6,
    theme: "stone",
    enter: "iris",
    node: () => <Research />,
  },
  {
    id: "telegram",
    name: "Telegram",
    len: 1.8,
    theme: "paper",
    enter: "arch",
    node: () => <Telegram />,
  },
  {
    id: "close",
    name: "Check a file",
    len: 0,
    theme: "stone",
    enter: "iris",
    node: () => <Close />,
  },
];

/** The whole landing page: nine scenes that open into one another as you scroll. */
export default function Film({
  tier,
  theme,
  onToggleTheme,
}: {
  tier: Tier;
  theme: "stone" | "paper";
  onToggleTheme: () => void;
}) {
  const dark = theme === "stone";
  const flat = tier === "c";
  const [root, setRoot] = useState<HTMLElement | null>(null);
  const [progress] = useState<FilmProgress>(() => ({ current: 0, hidden: false }));
  const active = useFilm(root, flat, progress);
  const attach = useCallback((node: HTMLDivElement | null) => setRoot(node), []);

  return (
    <TierContext.Provider value={tier}>
      <FilmNav theme={theme} onToggleTheme={onToggleTheme} />
      <div ref={attach} className={`film ${flat ? "flat" : ""}`}>
        {SCENES.map((scene, i) => {
          const last = i === SCENES.length - 1;
          return (
            <section
              key={scene.id}
              className={`scene ${last ? "last" : ""}`}
              data-id={scene.id}
              data-len={scene.len}
              data-enter={scene.enter}
              style={{ "--len": scene.len } as React.CSSProperties}
              aria-label={scene.name}
            >
              <div
                className="pane"
                data-theme={theme}
                data-alt={!dark && scene.theme === "stone" ? "true" : undefined}
                style={{ "--q": 0, "--t": i === 0 ? 1 : 0, "--x": 0 } as React.CSSProperties}
              >
                <ErrorBoundary fallback={null}>{scene.node(progress, tier, dark)}</ErrorBoundary>
              </div>
            </section>
          );
        })}
      </div>
      {!flat && (
        <div className="fcount" aria-hidden="true">
          <span>
            {String(active + 1).padStart(2, "0")} / {String(SCENES.length).padStart(2, "0")}
          </span>
          <i />
          <span>{SCENES[active].name}</span>
        </div>
      )}
    </TierContext.Provider>
  );
}
