import { CloudUpload, X } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { fileSize } from "../lib/format";
import { KINDS } from "../lib/kinds";
import { fileProblem, type FileRule } from "../lib/validate";

export type Kind = "audio" | "image" | "video" | "text";

interface Props {
  kind: Kind;
  label: string;
  hint: string;
  rule: FileRule;
  file: File | null;
  onChange: (file: File | null) => void;
  /** Photos can also be pasted from the clipboard. */
  paste?: boolean;
  /** A smaller drop area, for use beside another one. */
  compact?: boolean;
}

/** A drop area that turns into a file card once a file is chosen. */
export default function DropZone({
  kind,
  label,
  hint,
  rule,
  file,
  onChange,
  paste,
  compact,
}: Props) {
  const id = useId();
  const [over, setOver] = useState(false);
  const [made, setMade] = useState<{ file: File; url: string } | null>(null);
  const problem = file ? fileProblem(file, rule) : null;
  const preview = made && made.file === file && kind === "image" && !problem ? made.url : null;
  const Icon = KINDS[kind].icon;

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
      <p className="mb-2 text-sm font-medium">{label}</p>
      {file ? (
        <div className="flex items-center gap-3 rounded-xl border border-line bg-bg p-3">
          {preview ? (
            <img src={preview} alt="" className="size-12 rounded-lg object-cover" />
          ) : (
            <span className="grid size-12 flex-none place-items-center rounded-lg bg-sunken text-ink2">
              <Icon size={22} strokeWidth={1.5} aria-hidden="true" />
            </span>
          )}
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{file.name}</p>
            <p className="text-xs text-ink2">{fileSize(file.size)}</p>
          </div>
          <button
            type="button"
            onClick={() => onChange(null)}
            aria-label={`Remove ${file.name}`}
            className="abtn abtn-ghost size-9 !p-0"
          >
            <X size={18} strokeWidth={1.75} />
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
          className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed text-center transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-gold ${
            compact ? "px-4 py-7" : "px-6 py-10"
          } ${over ? "border-gold bg-goldsoft" : "border-line bg-bg hover:border-ink3"}`}
        >
          <span className="grid size-11 place-items-center rounded-full bg-sunken text-ink2">
            <CloudUpload size={22} strokeWidth={1.5} aria-hidden="true" />
          </span>
          <span className="text-sm font-medium">Drop a file here</span>
          <span className="text-[13px] text-ink2">
            or <span className="font-medium text-ink underline underline-offset-4">browse</span>
          </span>
          <input
            id={id}
            type="file"
            className="sr-only"
            accept={rule.extensions.map((item) => `.${item}`).join(",")}
            onChange={(event) => onChange(event.target.files?.[0] ?? null)}
          />
        </label>
      )}
      <p className="mt-2 text-xs text-ink2">{hint}</p>
      {problem && (
        <p role="alert" className="mt-2 text-sm text-ind">
          <span aria-hidden="true">✕ </span>
          {problem}
        </p>
      )}
    </div>
  );
}
