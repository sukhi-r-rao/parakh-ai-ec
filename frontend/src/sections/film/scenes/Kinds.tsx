import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router";
import { copy } from "../../../content/copy";
import { Art, Bars, Spectrogram } from "../shared";
import { ramp } from "../motion";

function Card({
  tab,
  title,
  caption,
  children,
  tilt,
}: {
  tab: string;
  title: string;
  caption: string;
  children: React.ReactNode;
  tilt: number;
}) {
  return (
    <Link
      to={`/analyse?tab=${tab}`}
      className="kcard"
      style={{ transform: `rotate(calc((var(--q) - 0.5) * ${tilt}deg))` }}
    >
      <div className="demo">{children}</div>
      <div>
        <h3 className="serif flex items-center justify-between text-[30px] leading-tight">
          {title}
          <ArrowUpRight size={22} strokeWidth={1.5} className="text-[#ff6a3d]" aria-hidden="true" />
        </h3>
        <p className="mt-2 text-sm leading-relaxed text-[#a7a9b6]">{caption}</p>
      </div>
    </Link>
  );
}

/** Scene 4: a long horizontal walk past the four kinds of file. */
export default function Kinds() {
  return (
    <div className="relative h-full">
      <div
        className="track [--tw:580] md:[--tw:320]"
        style={{ transform: `translate3d(calc(var(--q) * (var(--tw) - 100) * -1vw), 0, 0)` }}
      >
        <div className="w-[78vw] md:w-[42vw]">
          <p className="eyebrow-l">{copy.kinds.eyebrow}</p>
          <h2 className="giant mt-6 text-[clamp(44px,6.4vw,112px)]">
            {copy.kinds.title[0]}
            <br />
            <em className="text-gold">{copy.kinds.title[1]}</em>
          </h2>
        </div>
        <span className="kword">Voice</span>
        <Card tab="audio" title="Voice notes" caption={copy.kinds.voice} tilt={-3}>
          <Bars
            count={34}
            seed={2}
            hot={[
              [6, 11],
              [16, 22],
              [27, 30],
            ]}
            className="!h-24"
          />
          <Spectrogram className="mt-5 h-16 w-full rounded-[8px]" />
          <p className="mono mt-3 text-[#a7a9b6]">0:14 · 7 segments</p>
        </Card>
        <span className="kword italic">Photo</span>
        <Card tab="image" title="Photos" caption={copy.kinds.photo} tilt={3}>
          <div className="relative aspect-[4/3] overflow-hidden rounded-[10px]">
            <Art seed={0} className="absolute inset-0 size-full" />
            <div
              className="absolute inset-0 bg-[radial-gradient(circle_at_50%_42%,rgb(255_90_44/0.8),rgb(255_90_44/0.25)_35%,transparent_60%)] mix-blend-screen"
              style={{ clipPath: `inset(0 calc((1 - ${ramp(0.34, 0.5)}) * 100%) 0 0)` }}
              aria-hidden="true"
            />
          </div>
          <p className="mono mt-3 flex gap-4 text-[#a7a9b6]">
            <span>Low</span>
            <span className="text-[#ff6a3d]">Elevated</span>
            <span>High</span>
          </p>
        </Card>
        <span className="kword">Video</span>
        <Card tab="video" title="Videos" caption={copy.kinds.video} tilt={-3}>
          <div className="grid grid-cols-3 gap-1.5">
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="relative overflow-hidden rounded-[6px]"
                style={i === 3 ? { outline: "2px solid #ff6a3d" } : undefined}
              >
                <Art seed={i} face className="aspect-[3/4] w-full" />
                {i === 3 && (
                  <span className="mono absolute bottom-1 left-1 rounded bg-black/70 px-1 text-[9px] text-[#ff6a3d]">
                    0:12
                  </span>
                )}
              </div>
            ))}
          </div>
        </Card>
        <span className="kword italic">Text</span>
        <Card tab="text" title="Text" caption={copy.kinds.text} tilt={3}>
          <div className="space-y-3">
            {[92, 100, 74, 88, 60].map((w, i) => (
              <div
                key={i}
                className={`sent ${i === 1 || i === 3 ? "mark" : ""}`}
                style={{ width: `${w}%` }}
              />
            ))}
            <p className="mono pt-2 text-[#98a2b8]">Low reliability</p>
          </div>
        </Card>
        <div className="w-[16vw]" />
      </div>
      <div className="absolute inset-x-[clamp(20px,5vw,72px)] bottom-8 flex items-center gap-4 font-mono text-[11px] uppercase tracking-[0.1em] text-ink2">
        <span>Keep scrolling</span>
        <span className="relative h-px flex-1 bg-line">
          <i
            className="absolute inset-0 origin-left bg-gold"
            style={{ transform: `scaleX(var(--q))` }}
          />
        </span>
        <span>04</span>
      </div>
    </div>
  );
}
