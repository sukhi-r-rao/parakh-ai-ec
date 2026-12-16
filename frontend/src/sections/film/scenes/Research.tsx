import { copy } from "../../../content/copy";
import research from "../../../content/research.json";
import { site } from "../../../content/site";
import { ramp } from "../motion";

/** The same voice note, getting rougher each time it is passed on. */
function Wave({ level, w = 150 }: { level: number; w?: number }) {
  const points = Array.from({ length: 44 }, (_, i) => {
    const base = Math.sin(i * 0.5) * Math.sin(i * 0.13 + 1);
    const rough = Math.sin(i * 7.3 + level) * 0.14 * level + Math.sin(i * 17.1) * 0.07 * level;
    const step = 10 - level * 1.5;
    const y = level > 1 ? Math.round((base + rough) * step) / step : base + rough;
    return `${(i / 43) * w},${24 - y * 18}`;
  });
  return (
    <svg viewBox={`0 0 ${w} 48`} className="w-full" aria-hidden="true">
      <polyline
        points={points.join(" ")}
        fill="none"
        stroke="currentColor"
        strokeWidth={1.5}
        strokeLinejoin="round"
        opacity={1 - level * 0.13}
      />
    </svg>
  );
}

/** Scene 7: built for how files reach you, and tested like research. */
export default function Research() {
  const links = [
    ["Read the paper", site.paper],
    ["Browse the benchmark", site.benchmark],
    ["View the code", site.github],
  ].filter(([, url]) => url);
  const stops = copy.india.stops;
  return (
    <div className="fwrap flex flex-col justify-start gap-[clamp(16px,3vh,44px)] md:justify-center">
      <div className="grid gap-6 lg:grid-cols-[1fr_1fr] lg:items-end">
        <div>
          <p className="eyebrow-l">{copy.india.eyebrow}</p>
          <h2 className="giant mt-5 text-[clamp(44px,6.6vw,120px)]">
            Built for how
            <br />
            <em>files reach you.</em>
          </h2>
        </div>
        <ol className="hidden space-y-3 text-[clamp(15px,1.2vw,18px)] leading-snug text-ink2 md:block">
          {copy.india.points.map((point, i) => (
            <li
              key={point}
              className="grid grid-cols-[32px_1fr] border-t border-line pt-3"
              style={{ opacity: ramp(0.02 + i * 0.05, 0.1 + i * 0.05) }}
            >
              <span className="mono text-gold">0{i + 1}</span>
              {point}
            </li>
          ))}
        </ol>
      </div>

      <div className="relative grid grid-cols-5 gap-2 md:gap-4">
        {stops.map((stop, i) => (
          <div key={stop} style={{ opacity: ramp(0.12 + i * 0.07, 0.22 + i * 0.07) }}>
            <div className="mx-auto max-w-[170px] text-ink">
              <Wave level={i} />
            </div>
            <div className="relative my-3 grid h-2.5 place-items-center">
              <div
                className="jline"
                style={{ left: i === 0 ? "50%" : "-4px", right: i === 4 ? "50%" : "-4px" }}
              >
                <i style={{ transform: `scaleX(${ramp(0.12 + i * 0.07, 0.3 + i * 0.07)})` }} />
              </div>
              <i className="relative z-10 size-2.5 rounded-full bg-gold" />
            </div>
            <p className="mono text-center !normal-case !tracking-normal text-ink2 !text-[10px] md:!text-[11px]">
              {stop}
            </p>
          </div>
        ))}
      </div>

      <div>
        <h3 className="serif text-[clamp(26px,3vw,44px)] leading-tight">
          {copy.india.researchTitle}
        </h3>
        <ol className="mt-4 divide-y divide-line border-y border-line">
          {research.questions.map((q, i) => (
            <li
              key={q.id}
              className="grid grid-cols-[48px_1fr] items-center gap-3 py-[clamp(8px,1.6vh,16px)] md:grid-cols-[64px_1.5fr_1fr]"
              style={{
                opacity: ramp(0.5 + i * 0.1, 0.6 + i * 0.1),
                transform: `translateY(calc((1 - ${ramp(0.5 + i * 0.1, 0.6 + i * 0.1)}) * 14px))`,
              }}
            >
              <span className="mono text-gold">{q.id}</span>
              <p className="serif text-[clamp(17px,1.7vw,26px)] leading-tight">{q.question}</p>
              <p className="col-span-2 hidden text-sm text-ink2 md:col-span-1 md:block">
                {copy.india.pending}
              </p>
            </li>
          ))}
        </ol>
        {links.length > 0 && (
          <p className="mt-3 flex flex-wrap justify-end gap-x-8">
            {links.map(([label, url]) => (
              <a
                key={label}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="textlink"
              >
                {label}
              </a>
            ))}
          </p>
        )}
      </div>
    </div>
  );
}
