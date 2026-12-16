import { copy } from "../../../content/copy";
import { Bars } from "../shared";
import { ramp } from "../motion";

const HOT: [number, number][] = [
  [6, 11],
  [19, 24],
  [29, 34],
];

/** Scene 2: the moment of doubt. A loupe passes over the voice note and finds what the ear cannot. */
export default function Doubt() {
  const words = copy.problem.body.split(" ");
  const total = words.length;
  const sweep = ramp(0.18, 0.82);
  return (
    <div className="fwrap grid items-center gap-10 lg:grid-cols-[1.25fr_1fr]">
      <div>
        <p className="eyebrow-l" style={{ opacity: "var(--t)" }}>
          {copy.problem.eyebrow}
        </p>
        <h2 className="giant mt-6 text-[clamp(52px,8.2vw,150px)]">
          {copy.problem.title.map((line, i) => (
            <span className="mline" key={line}>
              <span style={{ transitionDelay: `${i * 80}ms` }}>
                {i === 1 ? <em className="text-gold">{line}</em> : line}
              </span>
            </span>
          ))}
        </h2>
        <p className="mt-8 hidden max-w-[52ch] text-[clamp(16px,1.35vw,21px)] leading-[1.55] md:block">
          {words.map((word, i) => (
            <span
              key={i}
              style={{
                opacity: `clamp(0.16, calc(0.16 + (((var(--q) - 0.04) / 0.62) * ${total} - ${i}) * 0.84), 1)`,
              }}
            >
              {word}{" "}
            </span>
          ))}
        </p>
        <p className="mt-6 text-lg font-medium md:hidden">{copy.problem.body2}</p>
      </div>

      <div
        className="phone"
        style={
          {
            transform: `translateY(calc((1 - var(--t)) * 120px))`,
            "--lx": `calc(-10% + ${sweep} * 125%)`,
            "--lr": `calc(${ramp(0.14, 0.24)} * 54px)`,
          } as React.CSSProperties
        }
      >
        <div className="phone-screen">
          <div className="mono flex items-center gap-2 text-[#a7a9b6]">
            <span className="grid size-6 place-items-center rounded-full bg-[#2a2230] text-[11px] text-[#f3efe7]">
              R
            </span>
            Rohan
          </div>
          <div className="bubble relative overflow-hidden">
            <p className="mono mb-2 !normal-case text-[#a7a9b6]">Forwarded</p>
            <div className="flex items-center gap-3">
              <span className="grid size-8 flex-none place-items-center rounded-full border border-white/20">
                <svg
                  viewBox="0 0 24 24"
                  width="12"
                  height="12"
                  fill="currentColor"
                  aria-hidden="true"
                >
                  <path d="M7 4l13 8-13 8z" />
                </svg>
              </span>
              <div className="relative flex-1">
                <Bars count={36} seed={1} />
                <div className="lensed" aria-hidden="true">
                  <Bars count={36} seed={1} hot={HOT} />
                </div>
                <span className="lens-ring" aria-hidden="true" />
              </div>
              <span className="mono text-[#a7a9b6]">0:14</span>
            </div>
            <p
              className="mono mt-3 !text-[10px] !text-[#ff6a3d]"
              style={{ opacity: ramp(0.7, 0.8) }}
            >
              Indicators detected · 3 of 7 segments
            </p>
          </div>
          <div
            className="bubble out"
            style={{
              opacity: ramp(0.02, 0.1),
              transform: `translateY(calc((1 - ${ramp(0.02, 0.1)}) * 16px))`,
            }}
          >
            {copy.problem.message}
          </div>
          <p
            className="mt-auto text-center text-sm text-[#a7a9b6]"
            style={{ opacity: ramp(0.84, 0.94) }}
          >
            {copy.problem.body2}
          </p>
        </div>
      </div>
    </div>
  );
}
