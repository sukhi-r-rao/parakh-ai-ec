import {
  Fragment,
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import type { Tier } from "../../lib/device";

export const TierContext = createContext<Tier>("c");
export const useTier = () => useContext(TierContext);

/** True once the element has scrolled into view (or at once on the still tier). */
export function useInView<T extends HTMLElement>(threshold = 0.25) {
  const [node, setNode] = useState<T | null>(null);
  const tier = useTier();
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    if (!node || tier === "c" || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setSeen(true);
          observer.disconnect();
        }
      },
      { threshold },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [node, tier, threshold]);
  return {
    attach: setNode,
    className: tier === "c" ? "static" : seen ? "in" : "",
    seen: seen || tier === "c",
  };
}

/** A headline whose lines rise into view one after another. */
export function Lines({
  lines,
  as: Tag = "h2",
  className = "d-l",
}: {
  lines: ReactNode[];
  as?: "h1" | "h2";
  className?: string;
}) {
  return (
    <Tag className={className}>
      {lines.map((line, i) => (
        <Fragment key={i}>
          <span className="mask">
            <span style={{ "--i": i } as React.CSSProperties}>{line}</span>
          </span>
          {i < lines.length - 1 ? " " : null}
        </Fragment>
      ))}
    </Tag>
  );
}

const noise = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** Deterministic voice-like bar heights, 0 to 1. */
export const barHeights = (count: number, seed = 0) =>
  Array.from({ length: count }, (_, n) => {
    const t = (n / count) * 14 + seed;
    return (
      Math.min(
        1,
        Math.max(
          0.08,
          Math.abs(Math.sin(t * 2.3) * Math.sin(t * 0.71 + 1)) * 0.9 +
            noise(Math.floor(t * 9)) * 0.3,
        ),
      ) *
      (0.55 + 0.45 * noise(n + seed * 31))
    );
  });

export function Bars({
  count = 40,
  seed = 0,
  hot = [] as [number, number][],
  className = "",
}: {
  count?: number;
  seed?: number;
  hot?: [number, number][];
  className?: string;
}) {
  const heights = barHeights(count, seed);
  return (
    <div className={`bars ${className}`} aria-hidden="true">
      {heights.map((h, i) => (
        <i
          key={i}
          className={hot.some(([a, b]) => i >= a && i < b) ? "hot" : undefined}
          style={{ height: `${h * 100}%`, "--i": i } as React.CSSProperties}
        />
      ))}
    </div>
  );
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return <p className="mono eyebrow !text-gold">{children}</p>;
}

/** A drawn stand-in "photo" so the demos need no downloaded images. */
export function Art({
  seed = 0,
  face = false,
  className = "",
}: {
  seed?: number;
  face?: boolean;
  className?: string;
}) {
  const tints = [
    ["#6b5a45", "#d4a93a"],
    ["#4b5348", "#b9a26a"],
    ["#5a4a44", "#c98a5c"],
  ][seed % 3];
  const id = `g${seed}`;
  return (
    <svg
      viewBox="0 0 160 120"
      className={className}
      role="img"
      aria-label="Example photo"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={tints[0]} />
          <stop offset="1" stopColor={tints[1]} />
        </linearGradient>
      </defs>
      <rect width="160" height="120" fill={`url(#${id})`} />
      <path d={`M0 90 Q40 ${60 + seed * 4} 80 88 T160 ${80 + seed * 3} V120 H0Z`} fill="#2b2418" />
      <circle cx="80" cy="52" r="14" fill="#171612" />
      <path d="M58 100 Q80 62 102 100Z" fill="#171612" />
      {face && (
        <rect
          x="64"
          y="38"
          width="32"
          height="32"
          fill="none"
          stroke="var(--gold)"
          strokeWidth="1.5"
        />
      )}
    </svg>
  );
}

/** A spectrogram drawn once into a canvas. */
export function Spectrogram({ className = "" }: { className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const stops = [
      [23, 22, 18],
      [74, 55, 24],
      [166, 124, 18],
      [232, 196, 104],
      [251, 246, 230],
    ];
    const loud = barHeights(canvas.width / 2, 0);
    for (let x = 0; x < canvas.width; x += 2) {
      const l = loud[x / 2];
      for (let y = 0; y < canvas.height; y += 2) {
        const f = 1 - y / canvas.height;
        const harmonics = Math.pow(Math.abs(Math.sin(f * 36 + Math.sin(x * 0.03) * 1.5)), 5);
        const v = Math.min(
          0.999,
          Math.max(
            0,
            l * (harmonics * (1 - f) * 1.15 + (1 - f) * 0.35) +
              noise(x * 7 + y * 131) * 0.16 * (1 - f * 0.6),
          ),
        );
        const k = v * (stops.length - 1);
        const i = Math.floor(k);
        const m = k - i;
        ctx.fillStyle = `rgb(${stops[i].map((c, j) => c + (stops[i + 1][j] - c) * m).join(",")})`;
        ctx.fillRect(x, y, 2, 2);
      }
    }
  }, []);
  return <canvas ref={ref} width={360} height={60} className={className} aria-hidden="true" />;
}
