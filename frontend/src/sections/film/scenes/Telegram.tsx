import { copy } from "../../../content/copy";
import { site } from "../../../content/site";
import { Bars } from "../shared";
import { ramp } from "../motion";

/** Scene 8: forward it, get an answer. The conversation plays as you scroll. */
export default function Telegram() {
  const m1 = ramp(0.08, 0.18);
  const m2 = ramp(0.3, 0.4);
  const m3 = ramp(0.52, 0.64);
  const pop = (r: string) => ({
    opacity: r,
    transform: `translateY(calc((1 - ${r}) * 22px)) scale(calc(0.96 + 0.04 * ${r}))`,
  });
  return (
    <div className="fwrap grid items-center gap-10 lg:grid-cols-[1.2fr_1fr]">
      <div>
        <p className="eyebrow-l">{copy.telegram.eyebrow}</p>
        <h2 className="giant mt-6 text-[clamp(44px,8vw,146px)]">
          Forward it.
          <br />
          <em className="text-gold">Get an answer.</em>
        </h2>
        <p className="mt-7 max-w-[44ch] text-[clamp(16px,1.4vw,21px)] leading-relaxed text-ink2">
          {copy.telegram.body}
        </p>
        {site.telegramBot ? (
          <a
            className="cta mt-8"
            href={`https://t.me/${site.telegramBot}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open Parakh Verify on Telegram
          </a>
        ) : (
          <p className="mono mt-8 !normal-case text-ink2">{copy.telegram.pending}</p>
        )}
      </div>
      <div className="phone" aria-label="Example Telegram conversation">
        <div className="phone-screen">
          <p className="mono text-center text-[#a7a9b6]">Parakh Verify</p>
          <div className="bubble out" style={pop(m1)}>
            <p className="mono mb-2 !normal-case text-[#a7a9b6]">Forwarded</p>
            <Bars
              count={26}
              seed={3}
              hot={[
                [6, 10],
                [16, 20],
              ]}
            />
          </div>
          <div
            className="bubble text-[#a7a9b6]"
            style={{
              ...pop(m2),
              opacity: `calc(${m2} * (1 - ${m3}))`,
              maxHeight: `calc(${m2} * (1 - ${m3}) * 60px)`,
              padding: `calc(${m2} * (1 - ${m3}) * 11px) 13px`,
              overflow: "hidden",
            }}
          >
            Checking…
          </div>
          <div className="bubble !max-w-[96%] text-[13px]" style={{ ...pop(m3) }}>
            {copy.telegram.reply.map(([lead, text], i) => (
              <p key={i} className={lead ? "" : "mt-1"}>
                {lead ? <strong className="font-semibold">{lead} </strong> : "- "}
                {text}
              </p>
            ))}
            <p className="mt-2 italic text-[#a7a9b6]">{copy.telegram.reply2}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
