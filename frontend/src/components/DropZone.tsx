import { useId, useState } from "react";
import { fileProblem, type FileRule } from "../lib/validate";

interface Props {
  label: string;
  hint: string;
  rule: FileRule;
  file: File | null;
  onChange: (file: File | null) => void;
}

export default function DropZone({ label, hint, rule, file, onChange }: Props) {
  const id = useId();
  const [over, setOver] = useState(false);
  const problem = file ? fileProblem(file, rule) : null;

  return (
    <div>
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
        className={`block cursor-pointer rounded-card border-2 border-dashed p-8 text-center focus-within:border-accent ${
          over ? "border-accent bg-amber-50" : "border-slate-400 bg-white"
        }`}
      >
        <span className="block font-semibold">{label}</span>
        <span className="mt-1 block text-sm text-slate-600">
          {file ? file.name : "Drag a file here, or choose one"}
        </span>
        <input
          id={id}
          type="file"
          className="sr-only"
          accept={rule.extensions.map((item) => `.${item}`).join(",")}
          onChange={(event) => onChange(event.target.files?.[0] ?? null)}
        />
      </label>
      <p className="mt-2 text-sm text-slate-600">{hint}</p>
      {problem && (
        <p role="alert" className="mt-1 text-sm text-red-800">
          ✕ {problem}
        </p>
      )}
    </div>
  );
}
