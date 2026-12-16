import { copy } from "../../../content/copy";
import { Bars } from "../shared";
import { ramp } from "../motion";

/** Scene 5: two voice notes slide into line, then the two answers appear. */
export default function Family() {
  return (
    <div
      className="fwrap flex flex-col justify-start md:justify-center"
      style={{ "--align": ramp(0.14, 0.66) } as React.CSSProperties}
    >
      <p className="eyebrow-l">{copy.family.eyebrow}</p>
      <h2 className="giant mt-5 text-[clamp(44px,7.2vw,130px)]">
        <em>{copy.family.title}</em>
      </h2>
      <p className="mt-5 hidden max-w-[60ch] text-[clamp(15px,1.3vw,19px)] leading-relaxed text-ink2 md:block">
        {copy.family.body}
      </p>

      <div className="mt-6 space-y-3 md:mt-7">
        <div className="strip">
          <p className="mono mb-2 text-ink2">Reference · a voice note you know is real</p>
          <Bars count={100} seed={0.4} />
        </div>
        <div className="strip sus">
          <p className="mono mb-2 text-ink2">Suspicious · the one asking for money</p>
          <Bars
            count={100}
            seed={0.4}
            hot={[
              [20, 33],
              [58, 72],
            ]}
          />
        </div>
        <div className="slide" aria-hidden="true">
          <div className="rail" />
          <div className="fill" />
          <div className="knob">Lining up</div>
        </div>
      </div>

      <div
        className="mt-5 grid gap-3 md:grid-cols-3"
        style={{
          opacity: ramp(0.72, 0.86),
          transform: `translateY(calc((1 - ${ramp(0.72, 0.86)}) * 24px))`,
        }}
      >
        <div className="rcard">
          <p className="mono text-ink2">Speaker match</p>
          <p className="serif mt-1 text-[26px]">Same speaker likely</p>
        </div>
        <div className="rcard !border-ind">
          <p className="mono text-ink2">Synthetic speech</p>
          <p className="serif mt-1 text-[26px] text-ind">Indicators detected</p>
        </div>
        <p className="rcard !border-gold text-[15px] leading-relaxed">{copy.family.advice}</p>
      </div>
    </div>
  );
}
