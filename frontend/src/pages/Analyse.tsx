import { useMutation, useQuery } from "@tanstack/react-query";
import * as Tabs from "@radix-ui/react-tabs";
import { useCallback, useState } from "react";
import { Helmet } from "react-helmet-async";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router";
import { ApiError, createAnalysis, getLimits, type Limits } from "../api/client";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowUp, ShieldCheck, Timer, UserX } from "lucide-react";
import { remember } from "../api/tokens";
import { addRecent } from "../lib/recent";
import DropZone from "../components/DropZone";
import { KINDS } from "../lib/kinds";
import { TEXT_WARNING } from "../lib/labels";
import { countWords, fileProblem } from "../lib/validate";

// Voice first, matching the product focus (frontend specification 10.1).
const TABS = [
  { id: "audio", label: "Voice note", icon: KINDS.audio.icon },
  { id: "voice", label: "Voice check", icon: KINDS.voice_check.icon },
  { id: "image", label: "Photo", icon: KINDS.image.icon },
  { id: "video", label: "Video", icon: KINDS.video.icon },
  { id: "text", label: "Text", icon: KINDS.text.icon },
] as const;

const IDEAS: { tab: (typeof TABS)[number]["id"]; title: string; body: string }[] = [
  {
    tab: "audio",
    title: "A forwarded voice note",
    body: "Someone asks for money or an OTP and the voice sounds like family.",
  },
  {
    tab: "voice",
    title: "Compare two voices",
    body: "Upload a genuine recording and the suspicious one together.",
  },
  {
    tab: "image",
    title: "A photo that looks too perfect",
    body: "See which regions of the picture influenced the result.",
  },
  {
    tab: "video",
    title: "A video that feels off",
    body: "Faces are checked frame by frame, with the sound checked separately.",
  },
];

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
  const client = useQueryClient();
  const { key } = useLocation();
  return (
    <Composer
      key={key}
      onDone={() => client.invalidateQueries({ queryKey: ["history"] })}
      navigate={navigate}
    />
  );
}

function Composer({
  onDone,
  navigate,
}: {
  onDone: () => void;
  navigate: ReturnType<typeof useNavigate>;
}) {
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
      addRecent({
        id: created.analysis_id,
        name: tab === "text" && !file ? "Pasted text" : (file?.name ?? "File"),
        modality: tab === "voice" ? "voice_check" : tab,
        at: Date.now(),
      });
      onDone();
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

  if (limits.isPending) return <div className="skeleton mx-auto mt-24 h-72 max-w-3xl" />;
  if (limits.isError) {
    return (
      <p role="alert" className="panel mx-auto mt-24 max-w-xl p-6">
        Can&apos;t reach Parakh right now. Your file hasn&apos;t been uploaded.{" "}
        <button
          className="font-medium underline underline-offset-4"
          onClick={() => limits.refetch()}
        >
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
    <div className="mx-auto flex max-w-3xl flex-col pt-4 md:pt-14">
      <Helmet>
        <title>New check · Parakh AI</title>
      </Helmet>
      <div className="text-center">
        <h1 className="text-[clamp(28px,4vw,40px)] font-semibold leading-tight tracking-tight">
          What would you like to check?
        </h1>
        <p className="mx-auto mt-3 max-w-[52ch] text-ink2">
          Upload a voice note, photo or video, or paste some text. Parakh looks for signs of AI
          generation and shows you the evidence.
        </p>
      </div>

      <Tabs.Root value={tab} onValueChange={choose} className="mt-10">
        <div className="panel overflow-hidden">
          <Tabs.List
            aria-label="Content type"
            className="scroll-thin flex gap-2 overflow-x-auto border-b border-line p-3"
          >
            {TABS.map(({ id, label, icon: Icon }) => (
              <Tabs.Trigger key={id} value={id} className="chip">
                <Icon size={16} strokeWidth={1.75} aria-hidden="true" />
                {label}
              </Tabs.Trigger>
            ))}
          </Tabs.List>

          <Tabs.Content value={tab} className="outline-none">
            <form
              onSubmit={(event) => {
                event.preventDefault();
                if (ready) submit.mutate();
              }}
            >
              <div className="space-y-5 p-5 md:p-6">
                {tab === "text" && (
                  <>
                    <label className="block">
                      <span className="text-sm font-medium">Paste the text</span>
                      <textarea
                        value={text}
                        disabled={file !== null}
                        onChange={(event) => setText(event.target.value)}
                        rows={8}
                        placeholder="Paste a message, an email or a paragraph…"
                        className="field mt-2 resize-y disabled:opacity-50"
                      />
                    </label>
                    <p className="text-xs text-ink2" aria-live="polite">
                      {words.toLocaleString("en-IN")} /{" "}
                      {rules.text.max_words.toLocaleString("en-IN")} words · minimum{" "}
                      {rules.text.min_words}
                    </p>
                    <DropZone
                      kind="text"
                      compact
                      label="Or upload a document"
                      hint={hint(rules, tab)}
                      rule={rules.text}
                      file={file}
                      onChange={setFile}
                    />
                    <p className="rounded-xl bg-goldsoft p-4 text-sm">
                      <strong className="mr-2 font-semibold text-gold">Low reliability</strong>
                      {TEXT_WARNING}
                    </p>
                  </>
                )}
                {tab === "voice" && (
                  <div className="grid gap-5 md:grid-cols-2">
                    <DropZone
                      kind="audio"
                      compact
                      label="1 · A voice you know is genuine"
                      hint={`At least ${rules.reference.min_seconds} seconds · at most ${rules.reference.max_seconds}`}
                      rule={rules.reference}
                      file={reference}
                      onChange={setReference}
                    />
                    <DropZone
                      kind="audio"
                      compact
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
                    label={
                      tab === "video" ? "A video" : tab === "image" ? "A photo" : "A voice note"
                    }
                    hint={hint(rules, tab)}
                    rule={rule}
                    file={file}
                    onChange={setFile}
                    paste={tab === "image"}
                  />
                )}
                {submit.isError && (
                  <p role="alert" className="rounded-xl bg-goldsoft p-4 text-sm text-ind">
                    {unreachable
                      ? "Can't reach Parakh right now. Your file hasn't been uploaded."
                      : `${submit.error.message} Check the file and try again.`}
                  </p>
                )}
              </div>
              <div className="flex items-center justify-between gap-4 border-t border-line bg-sunken/60 px-5 py-3 md:px-6">
                <p className="text-xs text-ink2">
                  Deleted within 24 hours unless you sign in and keep the result.
                </p>
                <button
                  type="submit"
                  disabled={!ready || submit.isPending}
                  className="abtn abtn-primary !min-h-11 !rounded-full !px-5"
                >
                  {submit.isPending ? "Uploading…" : "Check"}
                  {!submit.isPending && <ArrowUp size={16} strokeWidth={2.25} aria-hidden="true" />}
                </button>
              </div>
            </form>
          </Tabs.Content>
        </div>
      </Tabs.Root>

      <ul className="mt-6 grid gap-3 sm:grid-cols-2">
        {IDEAS.map((idea) => (
          <li key={idea.title}>
            <button
              type="button"
              onClick={() => choose(idea.tab)}
              className="panel group h-full w-full p-4 text-left transition-colors hover:border-ink3"
            >
              <span className="text-sm font-semibold">{idea.title}</span>
              <span className="mt-1 block text-[13px] leading-relaxed text-ink2">{idea.body}</span>
            </button>
          </li>
        ))}
      </ul>

      <ul className="mt-10 grid gap-4 border-t border-line pt-6 text-[13px] text-ink2 sm:grid-cols-3">
        <li className="flex items-start gap-2.5">
          <Timer size={16} className="mt-0.5 flex-none" aria-hidden="true" />
          Files are deleted within 24 hours.
        </li>
        <li className="flex items-start gap-2.5">
          <UserX size={16} className="mt-0.5 flex-none" aria-hidden="true" />
          No account needed to check a file.
        </li>
        <li className="flex items-start gap-2.5">
          <ShieldCheck size={16} className="mt-0.5 flex-none" aria-hidden="true" />
          <span>
            Parakh can&apos;t prove who made a file.{" "}
            <Link className="font-medium text-ink underline underline-offset-4" to="/about#limits">
              What it can&apos;t do
            </Link>
          </span>
        </li>
      </ul>
    </div>
  );
}
