import { useMutation, useQuery } from "@tanstack/react-query";
import * as Tabs from "@radix-ui/react-tabs";
import { useCallback, useState } from "react";
import { Helmet } from "react-helmet-async";
import { Link, useNavigate, useSearchParams } from "react-router";
import { ApiError, createAnalysis, getLimits, type Limits } from "../api/client";
import { remember } from "../api/tokens";
import DropZone from "../components/DropZone";
import { TEXT_WARNING } from "../lib/labels";
import { countWords, fileProblem } from "../lib/validate";

// Voice first, matching the product focus (frontend specification 10.1).
const TABS = [
  { id: "audio", label: "Voice note" },
  { id: "voice", label: "Voice check" },
  { id: "image", label: "Photo" },
  { id: "video", label: "Video" },
  { id: "text", label: "Text" },
] as const;

type Tab = (typeof TABS)[number]["id"];

const megabytes = (bytes: number) => Math.round(bytes / 1024 ** 2);
const list = (extensions: string[]) => extensions.map((item) => item.toUpperCase()).join(", ");

function hint(limits: Limits, tab: Tab): string {
  if (tab === "text") {
    const { min_words, max_words, max_bytes, extensions } = limits.text;
    return `English only · ${min_words}–${max_words.toLocaleString("en-IN")} words · or ${list(extensions)} up to ${megabytes(max_bytes)} MB`;
  }
  if (tab === "image") {
    const { extensions, max_bytes, min_side, max_side } = limits.image;
    return `${list(extensions)} · up to ${megabytes(max_bytes)} MB · ${min_side}–${max_side} px per side`;
  }
  const rule = tab === "video" ? limits.video : limits.audio;
  return `${list(rule.extensions)} · up to ${megabytes(rule.max_bytes)} MB · ${rule.min_seconds}–${rule.max_seconds} seconds`;
}

export default function Analyse() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [tab, setTab] = useState<Tab>(
    () => TABS.find(({ id }) => id === params.get("tab"))?.id ?? "audio",
  );
  const [file, setFile] = useState<File | null>(null);
  const [reference, setReference] = useState<File | null>(null);
  const [text, setText] = useState("");
  const limits = useQuery({ queryKey: ["limits"], queryFn: getLimits, staleTime: Infinity });

  const submit = useMutation({
    mutationFn: () => {
      if (tab === "text" && !file) return createAnalysis("text", { text });
      const body = new FormData();
      if (tab === "voice") {
        body.set("reference", reference!);
        body.set("suspicious", file!);
      } else {
        body.set("file", file!);
      }
      return createAnalysis(tab === "voice" ? "voice-check" : tab, body);
    },
    onSuccess: (created) => {
      remember(created.analysis_id, created.job_id, created.access_token);
      navigate(created.result ? `/results/${created.analysis_id}` : `/jobs/${created.job_id}`);
    },
  });

  const choose = useCallback(
    (next: string) => {
      setTab(next as Tab);
      setFile(null);
      setReference(null);
      submit.reset();
    },
    [submit],
  );

  if (limits.isPending) return <div className="skeleton h-96 max-w-3xl" />;
  if (limits.isError) {
    return (
      <p role="alert" className="card max-w-xl p-6">
        Can&apos;t reach Parakh right now. Your file hasn&apos;t been uploaded.{" "}
        <button className="textlink" onClick={() => limits.refetch()}>
          Try again
        </button>
      </p>
    );
  }

  const rules = limits.data;
  const words = countWords(text);
  const rule = tab === "voice" ? rules.audio : rules[tab];
  const fileOk = file !== null && !fileProblem(file, rule);
  let ready = fileOk;
  if (tab === "text" && !file) {
    ready = words >= rules.text.min_words && words <= rules.text.max_words;
  }
  if (tab === "voice") {
    ready = fileOk && reference !== null && !fileProblem(reference, rules.reference);
  }
  const unreachable = submit.isError && !(submit.error instanceof ApiError);

  return (
    <div className="max-w-3xl">
      <Helmet>
        <title>Check a file · Parakh AI</title>
      </Helmet>
      <h1 className="serif text-[clamp(34px,4.5vw,56px)] leading-[1.05]">
        What would you like to check?
      </h1>

      <Tabs.Root value={tab} onValueChange={choose} className="mt-8">
        <Tabs.List
          aria-label="Content type"
          className="flex flex-wrap gap-1 rounded-card border border-line bg-sunken p-1"
        >
          {TABS.map(({ id, label }) => (
            <Tabs.Trigger
              key={id}
              value={id}
              className="min-h-11 flex-1 whitespace-nowrap rounded-input px-4 text-sm font-medium text-ink2 transition-colors data-[state=active]:bg-raised data-[state=active]:text-ink data-[state=active]:shadow-[0_0_0_1px_var(--line)]"
            >
              {label}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        <Tabs.Content value={tab} className="mt-8 outline-none">
          <form
            className="space-y-6"
            onSubmit={(event) => {
              event.preventDefault();
              if (ready) submit.mutate();
            }}
          >
            {tab === "text" && (
              <>
                <label className="block">
                  <span className="font-medium">Paste the text</span>
                  <textarea
                    value={text}
                    disabled={file !== null}
                    onChange={(event) => setText(event.target.value)}
                    rows={9}
                    className="mt-3 w-full rounded-card border border-line bg-sunken p-4 leading-relaxed disabled:opacity-50"
                  />
                </label>
                <p className="mono text-ink2" aria-live="polite">
                  {words.toLocaleString("en-IN")} / {rules.text.max_words.toLocaleString("en-IN")}{" "}
                  words · minimum {rules.text.min_words}
                </p>
                <DropZone
                  kind="text"
                  label="Or upload a document"
                  hint={hint(rules, tab)}
                  rule={rules.text}
                  file={file}
                  onChange={setFile}
                />
                <p className="card border-gold p-4 text-sm">
                  <span className="mono mr-2 text-gold">Low reliability</span>
                  {TEXT_WARNING}
                </p>
              </>
            )}
            {tab === "voice" && (
              <div className="grid gap-6 md:grid-cols-2">
                <DropZone
                  kind="audio"
                  label="1 · A voice note you know is genuine (at least 5 seconds)"
                  hint={`At least ${rules.reference.min_seconds} seconds · at most ${rules.reference.max_seconds}`}
                  rule={rules.reference}
                  file={reference}
                  onChange={setReference}
                />
                <DropZone
                  kind="audio"
                  label="2 · The voice note you're unsure about"
                  hint={hint(rules, tab)}
                  rule={rules.audio}
                  file={file}
                  onChange={setFile}
                />
              </div>
            )}
            {(tab === "image" || tab === "audio" || tab === "video") && (
              <DropZone
                key={tab}
                kind={tab}
                label={tab === "video" ? "A video" : tab === "image" ? "A photo" : "A voice note"}
                hint={hint(rules, tab)}
                rule={rule}
                file={file}
                onChange={setFile}
                paste={tab === "image"}
              />
            )}

            {submit.isError && (
              <p role="alert" className="card border-ind p-4 text-ind">
                {unreachable
                  ? "Can't reach Parakh right now. Your file hasn't been uploaded."
                  : `${submit.error.message} Check the file and try again.`}
              </p>
            )}
            <button type="submit" disabled={!ready || submit.isPending} className="btn btn-primary">
              {submit.isPending ? "Uploading…" : "Check this file"}
            </button>
          </form>
        </Tabs.Content>
      </Tabs.Root>

      <ul className="mt-12 grid gap-3 border-t border-line pt-6 text-sm text-ink2 sm:grid-cols-3">
        <li>Files are deleted within 24 hours.</li>
        <li>No sign-up needed.</li>
        <li>
          Parakh can&apos;t prove who made a file.{" "}
          <Link
            className="text-ink underline decoration-gold underline-offset-4"
            to="/about#limits"
          >
            What it can&apos;t do
          </Link>
        </li>
      </ul>
    </div>
  );
}
