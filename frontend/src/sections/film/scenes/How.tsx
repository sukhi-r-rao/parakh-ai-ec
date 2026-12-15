import { FileAudio, Upload } from "lucide-react";
import { copy } from "../../../content/copy";
import { Bars, Spectrogram } from "../shared";
import { ramp } from "../motion";

const WORDS = ["Low", "Elevated", "Low", "High", "High", "Low", "Low"];
const SUMMARY = "Parakh found signs of a cloned voice in 3 of 7 segments.";

/** Scene 3: one stage, three layers. Drop the file, read the evidence, get the answer. */
export default function How() {
  const p1 = ramp(0.02, 0.3);
  const p2 = ramp(0.34, 0.62);
  const p3 = ramp(0.66, 0.94);
  const steps = copy.how.steps;
  const stageVars = { "--p1": p1, "--p2": p2, "--p3": p3 } as React.CSSProperties;
  const act = (i: number) =>
    i === 0
      ? `calc(1 - ${ramp(0.3, 0.38)})`
      : i === 2
        ? ramp(0.62, 0.7)
        : `min(${ramp(0.3, 0.38)}, calc(1 - ${ramp(0.62, 0.7)}))`;
  return (
    <div className="fwrap grid items-center gap-10 lg:grid-cols-[1fr_1.15fr]">
      <div className="relative">
        <p className="eyebrow-l">{copy.how.eyebrow}</p>
        <h2 className="giant mt-6 text-[clamp(44px,6vw,104px)]">
          {copy.how.title.split(" ").slice(0, 2).join(" ")}
          <br />
          <em>{copy.how.title.split(" ").slice(2).join(" ")}</em>
        </h2>
        <ol className="relative mt-10 space-y-6 pl-8">
          <div className="thread" aria-hidden="true">
            <i style={{ transform: `scaleY(${ramp(0.02, 0.94)})` }} />
          </div>
          {steps.map((step, i) => (
            <li key={step.title} style={{ opacity: `calc(0.28 + 0.72 * ${act(i)})` }}>
              <p className="mono text-gold">0{i + 1} / 03</p>
              <h3 className="serif mt-1 text-[clamp(28px,3vw,44px)] leading-[1.05]">
                {step.title}
              </h3>
              <p className="mt-1 hidden max-w-[44ch] text-ink2 md:block">{step.body}</p>
            </li>
          ))}
        </ol>
      </div>

      <div className="how-stage" style={stageVars}>
        <div className="layer" style={{ opacity: `clamp(0, calc(1 - ${p2} * 3), 1)` }}>
          <div className="grid place-items-center gap-3 rounded-[16px] border border-dashed border-line px-6 py-10 text-center">
            <Upload size={30} strokeWidth={1.25} className="text-ink2" aria-hidden="true" />
            <span className="serif text-[34px] leading-none">Drop a file here</span>
          </div>
          <div
            className="file mt-5 flex items-center gap-3 p-4"
            style={{
              transform: `translateY(calc((1 - ${p1}) * -90px))`,
              opacity: `clamp(0, calc(${p1} * 2), 1)`,
            }}
          >
            <FileAudio size={20} strokeWidth={1.5} className="text-gold" aria-hidden="true" />
            <span className="mono">Voice note · Opus · 214 KB</span>
          </div>
        </div>

        <div
          className="layer"
          style={{ opacity: `min(clamp(0, calc(${p2} * 3), 1), clamp(0, calc(1 - ${p3} * 3), 1))` }}
        >
          <Bars
            count={44}
            seed={0}
            hot={[
              [8, 14],
              [24, 34],
            ]}
            className="!h-16"
          />
          <div className="mt-2 grid grid-cols-7 gap-0.5">
            {WORDS.map((word, i) => (
              <span
                key={i}
                className={`mono block overflow-hidden border-t-2 px-1 py-1 !normal-case !tracking-normal text-[10px] md:px-1.5 md:text-[11px] ${word === "Low" ? "border-line" : "border-ind bg-ind/10"}`}
                style={{ opacity: `clamp(0.15, calc(${p2} * 8 - ${i}), 1)` }}
              >
                {word}
              </span>
            ))}
          </div>
          <Spectrogram className="mt-5 h-14 w-full rounded-[8px]" />
          <p className="mono mt-4 !normal-case text-ink2">Provenance: no information found</p>
        </div>

        <div className="layer" style={{ opacity: `clamp(0, calc(${p3} * 3), 1)` }}>
          <ul className="space-y-2">
            {[
              ["Indicators of AI generation detected", true],
              ["No strong indicators detected", false],
              ["Inconclusive", false],
            ].map(([text, chosen]) => (
              <li
                key={String(text)}
                className={`border-b py-2 text-lg ${chosen ? "border-gold" : "border-line text-ink3"}`}
              >
                {text}
              </li>
            ))}
          </ul>
          <p
            className="serif mt-6 text-[clamp(26px,2.6vw,38px)] leading-tight"
            style={{ clipPath: `inset(0 calc((1 - ${p3}) * 100%) 0 0)` }}
          >
            {SUMMARY}
          </p>
        </div>
      </div>
    </div>
  );
}
