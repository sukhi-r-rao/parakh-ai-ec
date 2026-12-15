import { useRef } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { band } from "../../lib/labels";
import { useAsset } from "./useAsset";

interface Frame {
  timestamp_s: number;
  score: number;
  thumbnail_url?: string | null;
}

interface Props {
  videoUrl: string | null | undefined;
  frames: Frame[];
  token: string;
}

// Frames are half a second apart, so whole seconds would repeat.
const moment = (seconds: number) => `${seconds.toFixed(1)}s`;

export default function VideoEvidence({ videoUrl, frames, token }: Props) {
  const source = useAsset(videoUrl, token);
  const video = useRef<HTMLVideoElement>(null);
  const top = frames
    .filter((frame) => frame.thumbnail_url)
    .sort((a, b) => a.timestamp_s - b.timestamp_s);

  function seek(seconds: number) {
    if (video.current) video.current.currentTime = seconds;
  }

  return (
    <div className="space-y-4">
      {source ? (
        <video
          ref={video}
          src={source}
          controls
          className="max-h-96 w-full rounded-input bg-sunken"
        />
      ) : (
        <div className="skeleton h-48" />
      )}
      <p className="text-sm text-ink2">
        Score of each sampled frame. Select a bar or a thumbnail to jump to that moment.
      </p>
      <ResponsiveContainer width="100%" height={120}>
        <BarChart data={frames}>
          <XAxis dataKey="timestamp_s" tickFormatter={moment} fontSize={12} />
          <YAxis domain={[0, 1]} hide />
          <Tooltip
            labelFormatter={(value) => moment(Number(value))}
            formatter={(value) => [band(Number(value)), "Score"]}
          />
          <Bar
            dataKey="score"
            fill="var(--gold)"
            isAnimationActive={false}
            cursor="pointer"
            onClick={(_, index) => seek(frames[index].timestamp_s)}
          />
        </BarChart>
      </ResponsiveContainer>
      <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        {top.map((frame) => (
          <li key={frame.timestamp_s}>
            <Thumbnail frame={frame} token={token} onSelect={seek} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function Thumbnail(props: { frame: Frame; token: string; onSelect: (seconds: number) => void }) {
  const source = useAsset(props.frame.thumbnail_url, props.token);
  const at = moment(props.frame.timestamp_s);
  return (
    <button onClick={() => props.onSelect(props.frame.timestamp_s)} className="w-full text-left">
      {source ? (
        <img src={source} alt={`Frame at ${at}`} className="w-full rounded-input" />
      ) : (
        <span className="block skeleton aspect-video" />
      )}
      <span className="mono mt-1 block !normal-case !tracking-normal text-ink2">
        {at}: {band(props.frame.score)}
      </span>
    </button>
  );
}
