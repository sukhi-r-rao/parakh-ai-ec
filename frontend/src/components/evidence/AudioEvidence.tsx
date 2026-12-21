import { Pause, Play } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import WaveSurfer from "wavesurfer.js";
import { band, clock } from "../../lib/labels";
import { useAsset } from "./useAsset";

interface Segment {
  start_s: number;
  end_s: number;
  score: number;
}

interface Props {
  audioUrl: string | null | undefined;
  spectrogramUrl?: string;
  segments?: Segment[];
  token: string;
  title: string;
}

// Raised segments get the indicator colour at low saturation; the word is always shown.
const tone = (score: number) =>
  score >= 0.6
    ? "border-ind bg-ind/10"
    : score >= 0.4
      ? "border-incon bg-incon/10"
      : "border-line bg-sunken";

const css = (name: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim();

export default function AudioEvidence(props: Props) {
  const source = useAsset(props.audioUrl, props.token);
  const spectrogram = useAsset(props.spectrogramUrl, props.token);
  const container = useRef<HTMLDivElement>(null);
  const player = useRef<WaveSurfer | null>(null);
  const [playing, setPlaying] = useState(false);
  const [broken, setBroken] = useState(false);
  const segments = props.segments ?? [];
  const strongest = [...segments].sort((a, b) => b.score - a.score).slice(0, 3);

  useEffect(() => {
    if (!source || !container.current) return;
    const wave = WaveSurfer.create({
      container: container.current,
      url: source,
      height: 72,
      normalize: true,
      barWidth: 2,
      barGap: 2,
      barRadius: 2,
      waveColor: css("--ink-2") || "#5b574d",
      progressColor: css("--gold") || "#a67c12",
      cursorColor: css("--gold") || "#a67c12",
    });
    wave.on("play", () => setPlaying(true));
    wave.on("pause", () => setPlaying(false));
    wave.on("error", () => setBroken(true));
    player.current = wave;
    return () => wave.destroy();
  }, [source]);

  function playFrom(seconds: number) {
    player.current?.setTime(seconds);
    void player.current?.play();
  }

  return (
    <div className="space-y-3">
      <p className="mono text-ink2">{props.title}</p>
      <div className="grid grid-cols-[48px_minmax(0,1fr)] items-center gap-4">
        {broken ? (
          <p className="col-span-2 text-sm">This browser cannot play the file.</p>
        ) : (
          <>
            <button
              className="grid size-12 place-items-center rounded-full bg-ink text-bg"
              aria-label={playing ? "Pause" : "Play"}
              onClick={() => void player.current?.playPause()}
            >
              {playing ? (
                <Pause size={20} aria-hidden="true" />
              ) : (
                <Play size={20} className="translate-x-px" aria-hidden="true" />
              )}
            </button>
            <div ref={container} />
          </>
        )}
      </div>
      {segments.length > 0 && (
        <>
          <ul aria-label="Segment scores" className="flex gap-0.5 md:ml-16">
            {segments.map((segment) => {
              const name = `${clock(segment.start_s)} to ${clock(segment.end_s)}: ${band(segment.score)}`;
              return (
                <li key={segment.start_s} className="min-w-0 flex-1">
                  <button
                    title={name}
                    aria-label={name}
                    onClick={() => playFrom(segment.start_s)}
                    className={`block min-h-11 w-full border-t-4 px-1.5 py-1 text-left ${tone(segment.score)}`}
                  >
                    <span className="mono block truncate !normal-case !tracking-normal text-[11px]">
                      {band(segment.score)}
                    </span>
                    <span className="mono block text-[11px] text-ink2">
                      {clock(segment.start_s)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
          <p className="text-sm text-ink2 md:ml-16">
            Each part is a few seconds long. Select one to play it. Strongest parts:{" "}
            {strongest
              .map(
                (segment) =>
                  `${clock(segment.start_s)} to ${clock(segment.end_s)} (${band(segment.score)})`,
              )
              .join(", ")}
            .
          </p>
        </>
      )}
      {spectrogram && (
        <figure className="pt-3">
          <figcaption className="mono mb-2 text-ink2">Spectrogram</figcaption>
          <img src={spectrogram} alt="Spectrogram" className="w-full rounded-input" />
        </figure>
      )}
    </div>
  );
}
