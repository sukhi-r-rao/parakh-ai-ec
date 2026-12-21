import { useEffect, useState } from "react";

/**
 * The scroll film. Each scene is a full screen that stays put while you scroll, runs its own
 * little story, and is then covered by the next scene opening like a lens or a doorway.
 *
 * The engine only writes three numbers onto each scene, as CSS variables:
 *   --q  how far through its own story the scene is (0 to 1)
 *   --t  how far open it is while arriving (0 to 1)
 *   --x  how far the next scene has covered it (0 to 1)
 * Everything on screen is plain CSS that reads those numbers, so it stays smooth.
 */

/** A CSS expression that goes from 0 to 1 as the scene's --q goes from a to b. */
export const ramp = (a: number, b: number, v = "--q") =>
  `clamp(0, calc((var(${v}) - ${a}) / ${(b - a).toFixed(4)}), 1)`;

/** A CSS expression for "1 inside the window a..b, fading in over fin and out over fout". */
export const window_ = (a: number, b: number, fade = 0.06) =>
  `min(${ramp(a, a + fade)}, calc(1 - ${ramp(b - fade, b)}))`;

export const mix = (r: string, from: number | string, to: number | string, unit = "") =>
  `calc(${from}${unit} + (${to} - ${from}) * ${r}${unit ? "" : ""})`;

/** Moves something from `from` px to `to` px along with a ramp. */
export const px = (r: string, from: number, to: number) =>
  `calc(${from}px + ${to - from}px * ${r})`;

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export interface FilmProgress {
  current: number;
  hidden: boolean;
}

interface Scene {
  wrap: HTMLElement;
  pane: HTMLElement;
  len: number;
  kind: string;
  offset: number;
  last: boolean;
}

/** Runs the film. `flat` turns everything off and leaves a plain stacked page. */
export function useFilm(root: HTMLElement | null, flat: boolean, progress: FilmProgress) {
  const [active, setActive] = useState(0);

  useEffect(() => {
    if (!root) return;
    const wraps = Array.from(root.querySelectorAll<HTMLElement>(":scope > .scene"));
    if (flat) {
      wraps.forEach((w) => {
        const pane = w.firstElementChild as HTMLElement;
        pane.style.setProperty("--q", "1");
        pane.style.setProperty("--t", "1");
        pane.style.setProperty("--x", "0");
      });
      return;
    }
    const scenes: Scene[] = wraps.map((wrap, i) => ({
      wrap,
      pane: wrap.firstElementChild as HTMLElement,
      len: Number(wrap.dataset.len ?? 1),
      kind: wrap.dataset.enter ?? "iris",
      offset: 0,
      last: i === wraps.length - 1,
    }));
    let vh = window.innerHeight;
    let vw = window.innerWidth;
    const measure = () => {
      vh = window.innerHeight;
      vw = window.innerWidth;
      scenes.forEach((s) => {
        s.offset = s.wrap.getBoundingClientRect().top + window.scrollY;
      });
    };
    measure();

    let cur = window.scrollY;
    let frame = 0;
    let shown = -1;
    const diag = () => Math.hypot(vw, vh);

    const draw = () => {
      frame = 0;
      const target = window.scrollY;
      cur += (target - cur) * 0.14;
      if (Math.abs(target - cur) < 0.3) cur = target;
      let front = 0;
      scenes.forEach((s, i) => {
        const top = s.offset - cur;
        const t = i === 0 ? 1 : clamp01(1 - top / vh);
        const q = clamp01(-top / (s.len * vh));
        const next = scenes[i + 1];
        const x = next ? clamp01(1 - (next.offset - cur) / vh) : 0;
        const e = ease(t);
        if (t > 0.5) front = i;
        const { pane } = s;
        const gone = (x >= 1 && !s.last) || (i > 0 && t <= 0);
        pane.style.visibility = gone ? "hidden" : "visible";
        if (gone) return;
        pane.style.setProperty("--q", q.toFixed(4));
        pane.style.setProperty("--t", e.toFixed(4));
        pane.style.setProperty("--x", x.toFixed(4));
        const lift = i > 0 && top > 0 ? -top : 0;
        pane.style.transform = `translate3d(0,${lift}px,0) scale(${(1 - ease(x) * 0.06).toFixed(4)})`;
        if (i > 0 && t < 1) {
          if (s.kind === "arch") {
            const o = 1 - e;
            pane.style.clipPath = `inset(${(o * 100).toFixed(2)}% ${(o * 34).toFixed(2)}% 0% ${(o * 34).toFixed(2)}% round ${(o * 50).toFixed(2)}vw ${(o * 50).toFixed(2)}vw 0 0)`;
          } else {
            pane.style.clipPath = `circle(${(e * diag() * 0.72).toFixed(1)}px at 50% 52%)`;
          }
        } else {
          pane.style.clipPath = "none";
        }
        if (i === 0) {
          progress.current = q;
          progress.hidden = x >= 0.98;
        }
      });
      if (front !== shown) {
        shown = front;
        setActive(front);
      }
      if (cur !== target) frame = requestAnimationFrame(draw);
    };
    const kick = () => {
      if (!frame) frame = requestAnimationFrame(draw);
    };
    const onResize = () => {
      measure();
      kick();
    };
    // Links like #how glide to the scene with that id.
    const onClick = (event: MouseEvent) => {
      const link = (event.target as HTMLElement).closest<HTMLAnchorElement>('a[href^="#"]');
      const id = link?.getAttribute("href")?.slice(1);
      const scene = id ? scenes.find((s) => s.wrap.dataset.id === id) : undefined;
      if (!scene) return;
      event.preventDefault();
      // Land partway in, once the scene has finished opening.
      window.scrollTo({ top: scene.offset + vh * 1.02, behavior: "smooth" });
    };
    window.addEventListener("scroll", kick, { passive: true });
    window.addEventListener("resize", onResize);
    document.addEventListener("click", onClick);
    const settle = window.setTimeout(onResize, 700);
    kick();
    return () => {
      window.removeEventListener("scroll", kick);
      window.removeEventListener("resize", onResize);
      document.removeEventListener("click", onClick);
      cancelAnimationFrame(frame);
      clearTimeout(settle);
    };
  }, [root, flat, progress]);

  return active;
}
