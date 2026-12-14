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

const shade = (score: number) =>
  score >= 0.6 ? "bg-red-700" : score >= 0.4 ? "bg-slate-500" : "bg-green-700";

export default function AudioEvidence(props: Props) {
  const source = useAsset(props.audioUrl, props.token);
  const spectrogram = useAsset(props.spectrogramUrl, props.token);
  const container = useRef<HTMLDivElement>(null);
  const player = useRef<WaveSurfer | null>(null);
  const [playing, setPlaying] = useState(false);
  const [broken, setBroken] = useState(false);
  const segments = props.segments ?? [];

  useEffect(() => {
    if (!source || !container.current) return;
    const wave = WaveSurfer.create({
      container: container.current,
      url: source,
      height: 64,
      normalize: true,
      waveColor: "#64748b",
      progressColor: "#855b00",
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
    <div className="space-y-2">
      <p className="font-semibold">{props.title}</p>
      <div ref={container} />
      {broken ? (
        <p className="text-sm">This browser cannot play the file.</p>
      ) : (
        <button
          className="rounded-lg border border-slate-400 bg-white px-4 py-1 text-sm"
          onClick={() => void player.current?.playPause()}
        >
          {playing ? "Pause" : "Play"}
        </button>
      )}
      {segments.length > 0 && (
        <>
          <ul aria-label="Segment scores" className="flex h-8 gap-px">
            {segments.map((segment) => {
              const name = `${clock(segment.start_s)} to ${clock(segment.end_s)}: ${band(segment.score)}`;
              return (
                <li key={segment.start_s} className="flex-1">
                  <button
                    title={name}
                    aria-label={name}
                    onClick={() => playFrom(segment.start_s)}
                    className={`h-full w-full ${shade(segment.score)}`}
                  />
                </li>
              );
            })}
          </ul>
          <p className="text-sm text-slate-600">
            Score of each 4-second segment. Select one to play it. Red: raised. Grey: uncertain.
            Green: low.
          </p>
        </>
      )}
      {spectrogram && <img src={spectrogram} alt="Spectrogram" className="w-full rounded-lg" />}
    </div>
  );
}
