import type { Label } from "../../../api/client";
import Seal from "../../../components/Seal";
import { copy } from "../../../content/copy";
import { LABELS } from "../../../lib/labels";
import { ramp } from "../motion";

// How strongly answer i is "on" as the scene scrolls: 0 to 1, in thirds.
const on = (i: number) =>
  i === 0
    ? `calc(1 - ${ramp(0.3, 0.4)})`
    : i === 2
      ? ramp(0.6, 0.7)
      : `min(${ramp(0.3, 0.4)}, calc(1 - ${ramp(0.6, 0.7)}))`;

/** Scene 6: three answers, one at a time, each inside an arched window. */
export default function Answers() {
  const outcomes = copy.honest.outcomes;
  return (
    <div className="fwrap grid items-center gap-8 lg:grid-cols-[1.3fr_1fr]">
      <div>
        <p className="eyebrow-l">{copy.honest.eyebrow}</p>
        <h2 className="mt-6 space-y-1">
          {outcomes.map((o, i) => {
            const label = o.key as Label;
            return (
              <span
                key={o.key}
                className={`giant block text-[clamp(40px,6.6vw,118px)] ${LABELS[label].tone} ${i === 2 ? "italic" : ""}`}
                style={{
                  opacity: `calc(0.14 + 0.86 * ${on(i)})`,
                  transform: `translateX(calc(${on(i)} * 28px))`,
                }}
              >
                {LABELS[label].text}
              </span>
            );
          })}
        </h2>
        <p
          className="serif mt-8 max-w-[30ch] text-[clamp(20px,2vw,30px)] italic leading-snug text-ink2"
          style={{ opacity: ramp(0.04, 0.14) }}
        >
          “{copy.honest.quote}”
        </p>
      </div>

      <div className="grid items-center gap-6 justify-items-center">
        <div className="arch">
          <div className="stack grid size-full place-items-center">
            {outcomes.map((o, i) => (
              <div
                key={o.key}
                className="w-[62%]"
                style={{ opacity: on(i), transform: `scale(calc(0.9 + 0.1 * ${on(i)}))` }}
              >
                <Seal label={o.key as Label} />
              </div>
            ))}
          </div>
        </div>
        <div className="stack grid w-full max-w-[420px]">
          {outcomes.map((o, i) => (
            <div
              key={o.key}
              style={{ opacity: on(i), transform: `translateY(calc((1 - ${on(i)}) * 16px))` }}
            >
              <p className="text-[17px] leading-snug">{o.meaning}</p>
              <p className="mono mt-4 text-gold">What to do next</p>
              <p className="mt-1 text-[17px] font-medium leading-snug">{o.next}</p>
              <p className="mt-3 text-sm leading-relaxed text-ink2">{o.why}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
