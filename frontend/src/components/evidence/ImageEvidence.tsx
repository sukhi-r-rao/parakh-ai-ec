import { useState } from "react";
import { useAsset } from "./useAsset";

interface Props {
  imageUrl: string | null | undefined;
  heatmapUrl: string | undefined;
  token: string;
}

export default function ImageEvidence({ imageUrl, heatmapUrl, token }: Props) {
  const image = useAsset(imageUrl, token);
  const heatmap = useAsset(heatmapUrl, token);
  const [opacity, setOpacity] = useState(40);
  const [visible, setVisible] = useState(true);

  if (!image) return <div className="h-48 animate-pulse rounded-card bg-slate-200" />;

  return (
    <div className="space-y-3">
      <div className="grid items-start gap-4 sm:grid-cols-2">
        <figure>
          <img src={image} alt="The uploaded image" className="w-full rounded-lg" />
          <figcaption className="mt-1 text-sm text-slate-600">Original</figcaption>
        </figure>
        <figure>
          <div className="relative">
            <img src={image} alt="The uploaded image with heatmap" className="w-full rounded-lg" />
            {heatmap && visible && (
              <img
                src={heatmap}
                alt=""
                className="absolute inset-0 h-full w-full rounded-lg"
                style={{ opacity: opacity / 100 }}
              />
            )}
          </div>
          <figcaption className="mt-1 text-sm text-slate-600">
            Regions that most influenced the model. This is not proof of manipulation.
          </figcaption>
        </figure>
      </div>
      <div className="flex flex-wrap items-center gap-4 text-sm">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={visible} onChange={() => setVisible(!visible)} />
          Show heatmap
        </label>
        <label className="flex items-center gap-2">
          Heatmap opacity
          <input
            type="range"
            min={0}
            max={100}
            value={opacity}
            onChange={(event) => setOpacity(Number(event.target.value))}
          />
        </label>
      </div>
    </div>
  );
}
