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

  if (!image) return <div className="skeleton h-48" />;

  return (
    <div className="space-y-4">
      <div className="grid items-start gap-4 sm:grid-cols-2">
        <figure>
          <img src={image} alt="The uploaded image" className="w-full rounded-input" />
          <figcaption className="mono mt-2 text-ink2">Original</figcaption>
        </figure>
        <figure>
          <div className="relative">
            <img
              src={image}
              alt="The uploaded image with heatmap"
              className="w-full rounded-input"
            />
            {heatmap && visible && (
              <img
                src={heatmap}
                alt=""
                className="absolute inset-0 h-full w-full rounded-input"
                style={{ opacity: opacity / 100 }}
              />
            )}
          </div>
          <figcaption className="mt-2 text-sm text-ink2">
            Regions that most influenced the model. This is not proof of manipulation.
          </figcaption>
        </figure>
      </div>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <label className="flex min-h-11 items-center gap-2">
          <input
            type="checkbox"
            className="size-4 accent-[var(--gold)]"
            checked={visible}
            onChange={() => setVisible(!visible)}
          />
          Show heatmap
        </label>
        <label className="flex min-h-11 items-center gap-2">
          Heatmap opacity
          <input
            type="range"
            min={0}
            max={100}
            value={opacity}
            className="accent-[var(--gold)]"
            onChange={(event) => setOpacity(Number(event.target.value))}
          />
        </label>
      </div>
    </div>
  );
}
