import { ArrowRight } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import { copy } from "../../../content/copy";
import type { Tier } from "../../../lib/device";
import { type FilmProgress, ramp } from "../motion";

/** Still picture for devices that cannot run the 3D loupe: the same idea, drawn in SVG. */
function HeroArt() {
  const bars = Array.from({ length: 64 }, (_, i) => {
    const h = 10 + Math.abs(Math.sin(i * 0.9) * Math.cos(i * 0.31)) * 120;
    const hot = (i / 64 > 0.58 && i / 64 < 0.72) || (i / 64 > 0.2 && i / 64 < 0.27);
    return { x: -190 + i * 6, h, hot };
  });
  return (
    <svg viewBox="-200 -200 400 400" aria-hidden="true">
      {bars.map((b, i) => (
        <line
          key={i}
          x1={b.x}
          y1={-b.h / 2}
          x2={b.x}
          y2={b.h / 2}
          stroke={b.hot ? "var(--gold)" : "currentColor"}
          strokeOpacity={b.hot ? 1 : 0.55}
          strokeWidth="2.6"
          strokeLinecap="round"
        />
      ))}
      <circle
        cx="40"
        cy="0"
        r="92"
        fill="var(--bg)"
        fillOpacity="0.35"
        stroke="currentColor"
        strokeWidth="7"
      />
      <path
        d="M-4 -50 A64 64 0 0 1 60 -66"
        stroke="currentColor"
        strokeOpacity="0.5"
        strokeWidth="3"
        fill="none"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function Hero({
  progress,
  tier,
  dark,
}: {
  progress: FilmProgress;
  tier: Tier;
  dark: boolean;
}) {
  const stage = useRef<HTMLDivElement>(null);
  const [live, setLive] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const host = stage.current;
    if (!host || tier === "c") return;
    let dispose = () => {};
    let cancelled = false;
    const idle = (
      window as Window & {
        requestIdleCallback?: (cb: () => void, o: { timeout: number }) => number;
      }
    ).requestIdleCallback;
    const go = () => {
      void import("../../../three/GlassStone").then(({ createGlassStone }) => {
        if (cancelled) return;
        dispose = createGlassStone({
          container: host,
          tier: tier === "a" ? "a" : "b",
          dark,
          progress,
          onReady: () => setLive(true),
          onFail: () => {
            setLive(false);
            setFailed(true);
          },
        });
      });
    };
    const id = idle ? idle(go, { timeout: 1200 }) : window.setTimeout(go, 300);
    return () => {
      cancelled = true;
      if (!idle) clearTimeout(id);
      dispose();
    };
  }, [tier, progress, dark]);

  const running = live && !failed;
  const out = ramp(0.0, 0.4);
  return (
    <div className="relative h-full">
      <div className={`hero-art ${running ? "off" : ""}`} aria-hidden="true">
        <HeroArt />
      </div>
      {!failed && tier !== "c" && (
        <div
          ref={stage}
          className={`hero-canvas ${running ? "live" : ""}`}
          style={{ opacity: `calc(1 - ${ramp(0.62, 1)})` } as React.CSSProperties}
          aria-hidden="true"
        />
      )}
      <h1 className={`hero-h1 giant ${!failed && tier !== "c" ? "is-live" : ""}`}>
        Know before <br />
        you <em className="text-gold">trust.</em>
      </h1>
      <div
        className="hero-copy"
        style={
          {
            opacity: `calc(1 - ${out})`,
            transform: `translateY(calc(${out} * -40px))`,
          } as React.CSSProperties
        }
      >
        <p className="eyebrow-l">{copy.hero.eyebrow}</p>
        <p className="lead mt-5 max-w-[46ch] text-[17px] leading-relaxed text-ink2 md:text-lg">
          {copy.hero.lead}
        </p>
        <div className="mt-7 flex flex-wrap items-center gap-6">
          <Link to="/analyse" className="cta ember">
            {copy.hero.primary}
            <span className="dot">
              <ArrowRight size={16} strokeWidth={1.75} />
            </span>
          </Link>
          <a href="#problem" className="textlink">
            {copy.hero.secondary}
          </a>
        </div>
        <p className="small mt-5 text-sm text-ink2">{copy.hero.small}</p>
      </div>
      <div className="cue" aria-hidden="true">
        Scroll
        <i />
      </div>
    </div>
  );
}
