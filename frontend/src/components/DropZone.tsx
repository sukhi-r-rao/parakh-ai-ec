import { AudioLines, FileText, Image as ImageIcon, Video, X } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { fileSize } from "../lib/format";
import { fileProblem, type FileRule } from "../lib/validate";

export type Kind = "audio" | "image" | "video" | "text";

const ICONS = { audio: AudioLines, image: ImageIcon, video: Video, text: FileText };

interface Props {
  kind: Kind;
  label: string;
  hint: string;
  rule: FileRule;
  file: File | null;
  onChange: (file: File | null) => void;
  /** Photos can also be pasted from the clipboard. */
  paste?: boolean;
}

export default function DropZone({ kind, label, hint, rule, file, onChange, paste }: Props) {
  const id = useId();
  const [over, setOver] = useState(false);
  const [made, setMade] = useState<{ file: File; url: string } | null>(null);
  const problem = file ? fileProblem(file, rule) : null;
  const preview = made && made.file === file && kind === "image" && !problem ? made.url : null;
  const Icon = ICONS[kind];

  useEffect(() => {
    if (!file || kind !== "image" || problem) return;
    const url = URL.createObjectURL(file);
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setMade({ file, url });
    return () => URL.revokeObjectURL(url);
  }, [file, kind, problem]);

  useEffect(() => {
    if (!paste) return;
    const onPaste = (event: ClipboardEvent) => {
      const image = [...(event.clipboardData?.files ?? [])].find((item) =>
        item.type.startsWith("image/"),
      );
      if (image) onChange(image);
    };
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
  }, [paste, onChange]);

  return (
    <div>
      <p className="mb-3 font-medium">{label}</p>
      {file ? (
        <div className="card flex items-center gap-4 p-4">
          {preview ? (
            <img src={preview} alt="" className="size-14 rounded-input object-cover" />
          ) : (
            <span className="grid size-14 place-items-center rounded-input bg-sunken text-ink2">
              <Icon size={24} strokeWidth={1.5} aria-hidden="true" />
            </span>
          )}
          <div className="min-w-0 flex-1">
            <p className="truncate font-medium">{file.name}</p>
            <p className="mono text-ink2">{fileSize(file.size)}</p>
          </div>
          <button
            type="button"
            onClick={() => onChange(null)}
            aria-label={`Remove ${file.name}`}
            className="grid size-11 place-items-center rounded-input hover:bg-sunken"
          >
            <X size={20} strokeWidth={1.5} />
          </button>
        </div>
      ) : (
        <label
          htmlFor={id}
          onDragOver={(event) => {
            event.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(event) => {
            event.preventDefault();
            setOver(false);
            onChange(event.dataTransfer.files[0] ?? null);
          }}
          className={`flex cursor-pointer flex-col items-center gap-3 rounded-card border px-6 py-12 text-center transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-gold ${
            over ? "border-solid border-gold bg-goldsoft" : "border-dashed border-line bg-raised"
          }`}
        >
          <span className="grid size-16 place-items-center rounded-full border border-line text-ink2">
            <Icon size={28} strokeWidth={1.25} aria-hidden="true" />
          </span>
          <span className="serif text-[28px] leading-tight">Drop a file here</span>
          <span className="textlink">or choose from your device</span>
          <input
            id={id}
            type="file"
            className="sr-only"
            accept={rule.extensions.map((item) => `.${item}`).join(",")}
            onChange={(event) => onChange(event.target.files?.[0] ?? null)}
          />
        </label>
      )}
      <p className="mono mt-3 text-ink2">{hint}</p>
      {problem && (
        <p role="alert" className="mt-2 text-sm text-ind">
          <span aria-hidden="true">✕ </span>
          {problem}
        </p>
      )}
    </div>
  );
}
