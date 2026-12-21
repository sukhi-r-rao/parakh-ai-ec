import { useCallback, useState, type ReactNode } from "react";
import ErrorBoundary from "../../components/ErrorBoundary";
import type { Tier } from "../../lib/device";
import "./film.css";
import { type FilmProgress, useFilm } from "./motion";
import { TierContext } from "./shared";

export interface StoryScene {
  id: string;
  name: string;
  /** How many extra screens of scrolling the scene's own animation takes. */
  len: number;
  node: (progress: FilmProgress) => ReactNode;
}

/**
 * A short run of film scenes inside an ordinary page: each scene after the first opens out of a
 * growing circle, and the page scrolls on normally after the last one.
 */
export default function Story({
  scenes,
  tier,
  theme,
}: {
  scenes: StoryScene[];
  tier: Tier;
  theme: string;
}) {
  const flat = tier === "c";
  const [root, setRoot] = useState<HTMLElement | null>(null);
  const [progress] = useState<FilmProgress>(() => ({ current: 0, hidden: false }));
  useFilm(root, flat, progress);
  const attach = useCallback((node: HTMLDivElement | null) => setRoot(node), []);

  return (
    <TierContext.Provider value={tier}>
      <div ref={attach} className={`film story ${flat ? "flat" : ""}`}>
        {scenes.map((scene, i) => (
          <section
            key={scene.id}
            id={scene.id}
            className={`scene ${i === scenes.length - 1 ? "tail" : ""}`}
            data-id={scene.id}
            data-len={scene.len}
            data-enter="iris"
            style={{ "--len": scene.len } as React.CSSProperties}
            aria-label={scene.name}
          >
            <div
              className="pane"
              data-theme={theme}
              style={{ "--q": 0, "--t": i === 0 ? 1 : 0, "--x": 0 } as React.CSSProperties}
            >
              <ErrorBoundary fallback={null}>{scene.node(progress)}</ErrorBoundary>
            </div>
          </section>
        ))}
      </div>
    </TierContext.Provider>
  );
}
