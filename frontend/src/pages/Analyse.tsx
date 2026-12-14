import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate } from "react-router";
import { createAnalysis, getLimits, type Limits } from "../api/client";
import { remember } from "../api/tokens";
import DropZone from "../components/DropZone";
import { countWords, fileProblem } from "../lib/validate";

const TABS = [
  { id: "text", label: "Text" },
  { id: "image", label: "Image" },
  { id: "audio", label: "Audio" },
  { id: "voice-check", label: "Voice check" },
  { id: "video", label: "Video" },
] as const;

type Tab = (typeof TABS)[number]["id"];

const megabytes = (bytes: number) => Math.round(bytes / 1024 ** 2);
const list = (extensions: string[]) => extensions.map((item) => `.${item}`).join(", ");

function hint(limits: Limits, tab: Tab): string {
  if (tab === "text") {
    const { min_words, max_words, max_bytes, extensions } = limits.text;
    return `English only. ${min_words} to ${max_words.toLocaleString("en-IN")} words. Or a ${list(extensions)} file up to ${megabytes(max_bytes)} MB.`;
  }
  if (tab === "image") {
    const { extensions, max_bytes, min_side, max_side } = limits.image;
    return `${list(extensions)}, up to ${megabytes(max_bytes)} MB, ${min_side} to ${max_side} pixels per side.`;
  }
  const rule = tab === "video" ? limits.video : limits.audio;
  return `${list(rule.extensions)}, up to ${megabytes(rule.max_bytes)} MB, ${rule.min_seconds} to ${rule.max_seconds} seconds.`;
}

export default function Analyse() {
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>("image");
  const [file, setFile] = useState<File | null>(null);
  const [reference, setReference] = useState<File | null>(null);
  const [text, setText] = useState("");
  const limits = useQuery({ queryKey: ["limits"], queryFn: getLimits, staleTime: Infinity });

  const submit = useMutation({
    mutationFn: () => {
      if (tab === "text" && !file) return createAnalysis("text", { text });
      const body = new FormData();
      if (tab === "voice-check") {
        body.set("reference", reference!);
        body.set("suspicious", file!);
      } else {
        body.set("file", file!);
      }
      return createAnalysis(tab, body);
    },
    onSuccess: (created) => {
      remember(created.analysis_id, created.job_id, created.access_token);
      navigate(created.result ? `/results/${created.analysis_id}` : `/jobs/${created.job_id}`);
    },
  });

  function choose(next: Tab) {
    setTab(next);
    setFile(null);
    setReference(null);
    submit.reset();
  }

  if (limits.isPending) return <div className="h-64 animate-pulse rounded-card bg-slate-200" />;
  if (limits.isError) {
    return (
      <p role="alert">
        {limits.error.message}{" "}
        <button className="text-accent underline" onClick={() => limits.refetch()}>
          Try again
        </button>
      </p>
    );
  }

  const rules = limits.data;
  const words = countWords(text);
  const rule = tab === "voice-check" ? rules.audio : rules[tab];
  const fileOk = file !== null && !fileProblem(file, rule);
  let ready = fileOk;
  if (tab === "text" && !file) {
    ready = words >= rules.text.min_words && words <= rules.text.max_words;
  }
  if (tab === "voice-check") {
    ready = fileOk && reference !== null && !fileProblem(reference, rules.reference);
  }

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-semibold">Analyse</h1>
      <div role="tablist" aria-label="Content type" className="flex flex-wrap gap-2">
        {TABS.map(({ id, label }) => (
          <button
            key={id}
            role="tab"
            id={`tab-${id}`}
            aria-selected={tab === id}
            aria-controls="panel"
            onClick={() => choose(id)}
            className={`rounded-lg border px-4 py-2 text-sm ${
              tab === id
                ? "border-accent bg-accent font-semibold text-white"
                : "border-slate-300 bg-white"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <form
        id="panel"
        role="tabpanel"
        aria-labelledby={`tab-${tab}`}
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (ready) submit.mutate();
        }}
      >
        {tab === "text" && (
          <>
            <label className="block">
              <span className="font-semibold">Paste the text</span>
              <textarea
                value={text}
                disabled={file !== null}
                onChange={(event) => setText(event.target.value)}
                rows={8}
                className="mt-2 w-full rounded-card border border-slate-400 bg-white p-4 disabled:bg-slate-100"
              />
            </label>
            <p className="text-sm text-slate-600" aria-live="polite">
              {words} words
            </p>
            <DropZone
              label="Or upload a document"
              hint={hint(rules, tab)}
              rule={rules.text}
              file={file}
              onChange={setFile}
            />
            {file && (
              <button type="button" className="text-sm underline" onClick={() => setFile(null)}>
                Remove file and paste text instead
              </button>
            )}
          </>
        )}
        {tab === "voice-check" && (
          <>
            <DropZone
              key="reference"
              label="Reference: a genuine voice note from the person"
              hint={`At least ${rules.reference.min_seconds} seconds of speech, at most ${rules.reference.max_seconds}.`}
              rule={rules.reference}
              file={reference}
              onChange={setReference}
            />
            <DropZone
              key="suspicious"
              label="Suspicious: the message you want to check"
              hint={hint(rules, tab)}
              rule={rules.audio}
              file={file}
              onChange={setFile}
            />
          </>
        )}
        {(tab === "image" || tab === "audio" || tab === "video") && (
          <DropZone
            key={tab}
            label={`Upload ${tab === "video" ? "a video" : tab === "image" ? "an image" : "audio"}`}
            hint={hint(rules, tab)}
            rule={rule}
            file={file}
            onChange={setFile}
          />
        )}

        {submit.isError && (
          <p role="alert" className="rounded-card border border-red-700 bg-red-50 p-4 text-red-900">
            {submit.error.message} Check the file and try again.
          </p>
        )}
        <button
          type="submit"
          disabled={!ready || submit.isPending}
          className="rounded-lg bg-accent px-6 py-3 font-semibold text-white hover:bg-accent-strong disabled:cursor-not-allowed disabled:bg-slate-400"
        >
          {submit.isPending ? "Uploading…" : "Submit"}
        </button>
      </form>
    </div>
  );
}
