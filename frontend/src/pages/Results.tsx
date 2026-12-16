import { useMutation, useQuery } from "@tanstack/react-query";
import { Download, Info, Trash2 } from "lucide-react";
import { lazy, Suspense, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  deleteAnalysis,
  getAnalysis,
  type AnalysisResult,
  type DetectorResult,
  type Label,
} from "../api/client";
import { forget, tokenFor } from "../api/tokens";
import Seal from "../components/Seal";
import StatusIcon, { StatusPill } from "../components/StatusIcon";
import {
  band,
  DETECTOR_NAMES,
  DISCLAIMER,
  DISCLAIMER_SHORT,
  LABELS,
  TEXT_WARNING,
  VOICE_ADVICE,
} from "../lib/labels";

// The viewers carry the chart and waveform libraries, so load them only when needed.
const ImageEvidence = lazy(() => import("../components/evidence/ImageEvidence"));
const AudioEvidence = lazy(() => import("../components/evidence/AudioEvidence"));
const VideoEvidence = lazy(() => import("../components/evidence/VideoEvidence"));

const PARTS: Record<string, string> = { video_face: "the video", audio_spoof: "the audio" };

export default function Results() {
  const id = useParams().id!;
  const token = tokenFor(id);
  const result = useQuery({
    queryKey: ["analysis", id],
    queryFn: () => getAnalysis(id, token!),
    enabled: token !== null,
    retry: false,
  });

  if (!token || result.isError) {
    return (
      <section className="mx-auto max-w-xl space-y-5 py-16">
        <h1 className="serif text-4xl">Result not available</h1>
        <p role="alert" className="text-ink2">
          {result.error?.message ??
            "A result can only be opened in the browser tab that created it, for 24 hours."}
        </p>
        <Link to="/analyse" className="btn btn-primary btn-s">
          Check a file
        </Link>
      </section>
    );
  }
  if (result.isPending) return <div className="skeleton h-72" />;
  return <Report result={result.data} token={token} />;
}

export function headline(result: AnalysisResult): { text: string; label: Label; tone: string } {
  if (result.modality === "voice_check") {
    // Only a detection is coloured: a green card would reassure someone facing a scam.
    const label: Label =
      result.overall.label === "indicators_detected" ? "indicators_detected" : "inconclusive";
    return { text: result.overall.summary, label, tone: LABELS[label].tone };
  }
  const label = result.overall.label;
  const shown = LABELS[label];
  if (result.overall.disagreement) {
    const parts = result.findings
      .filter((finding) => finding.label === "indicators_detected")
      .map((finding) => PARTS[finding.detector] ?? finding.detector);
    return { text: `${shown.text} in ${parts.join(" and ")}`, label, tone: shown.tone };
  }
  return { text: shown.text, label, tone: shown.tone };
}

export function Report({ result, token }: { result: AnalysisResult; token: string }) {
  const shown = headline(result);
  const warnings = result.warning_messages ?? {};
  const mock = "mock_result" in warnings;
  const voice = result.modality === "voice_check";
  const [full, setFull] = useState(false);
  const hasEvidence =
    result.status !== "failed" &&
    result.modality !== "text" &&
    result.findings.some(
      (finding) => (finding.evidence ?? []).length > 0 || result.input.media_url,
    );
  const meta = [
    result.modality.replace("_", " "),
    result.input.filename_display,
    result.input.duration_s ? `${result.input.duration_s} s` : null,
    `${result.input.size_bytes.toLocaleString("en-IN")} bytes`,
  ]
    .filter(Boolean)
    .join(" · ");
  const strongest = result.findings.find((finding) => finding.detector !== "speaker_match");

  return (
    <div>
      {mock && (
        <p role="alert" className="mb-3 flex gap-3 text-sm text-ink2">
          <Info size={20} strokeWidth={1.5} className="mt-px flex-none" aria-hidden="true" />
          <span>
            <strong className="font-semibold text-ink">Demonstration only.</strong> No model has
            analysed this file. The result below is made up to show how the screens work. Do not
            rely on it.
          </span>
        </p>
      )}

      <section
        aria-label="Assessment"
        className="card grid overflow-hidden md:grid-cols-[1fr_300px]"
      >
        <div className="p-6 md:p-10">
          <p className="mono break-all text-ink2">{meta}</p>
          <h1
            className={`serif mt-4 flex gap-4 text-[clamp(32px,4.2vw,52px)] leading-[1.04] ${shown.tone}`}
          >
            <span className="mt-[0.18em] flex-none">
              <StatusIcon label={shown.label} size={40} />
            </span>
            <span>{shown.text}</span>
          </h1>
          {!voice && (
            <p className="mt-4 max-w-[52ch] text-lg leading-relaxed md:text-xl">
              {result.overall.summary}
            </p>
          )}
          <p className="mt-6 max-w-[74ch] border-t border-line pt-4 text-sm text-ink2">
            {full ? DISCLAIMER : DISCLAIMER_SHORT}{" "}
            <button
              type="button"
              aria-expanded={full}
              onClick={() => setFull(!full)}
              className="text-ink underline decoration-gold underline-offset-4"
            >
              {full ? "Show less" : "Read full disclaimer"}
            </button>
          </p>
        </div>
        <div className="flex flex-col items-center justify-center gap-1 border-t border-line bg-sunken p-6 text-center md:border-l md:border-t-0">
          <div className="w-full max-w-[260px]">
            <Seal label={shown.label} />
          </div>
          {strongest && strongest.label !== "failed" && (
            <>
              <span className="mono text-ink2">Score band</span>
              <span className="serif text-4xl">
                {band(strongest.calibrated_probability, strongest.detector)}
              </span>
            </>
          )}
        </div>
      </section>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button
          className="btn btn-primary btn-s"
          disabled
          title="The PDF report comes with the real detectors"
        >
          <Download size={18} strokeWidth={1.5} aria-hidden="true" />
          Download PDF report
        </button>
        <Remove id={result.analysis_id} token={token} />
        <span className="ml-auto text-sm text-ink2">
          PDF and feedback arrive with the real detectors.
        </span>
      </div>

      <div
        className={`mt-8 grid items-start gap-6 ${hasEvidence || result.modality === "text" || voice ? "lg:grid-cols-[minmax(0,1fr)_340px]" : ""}`}
      >
        {(hasEvidence || result.modality === "text" || voice) && (
          <div className="min-w-0 space-y-6">
            {result.modality === "text" && (
              <p className="card p-5 text-sm">
                <span className="mono mr-2 text-gold">Low reliability</span>
                {TEXT_WARNING}
              </p>
            )}
            {voice && (
              <p className="card border-gold p-5">
                <span className="mono mb-2 block text-gold">What to do</span>
                {VOICE_ADVICE}
              </p>
            )}
            <Suspense fallback={<div className="skeleton h-64" />}>
              <Evidence result={result} token={token} />
            </Suspense>
          </div>
        )}
        <aside className="min-w-0 space-y-6">
          {result.overall.disagreement && (
            <p className="card border-gold p-4 text-sm">
              <strong className="font-semibold">The findings disagree.</strong> The video and the
              audio point different ways, so read each one below.
            </p>
          )}
          {result.findings.map((finding) => (
            <Finding key={finding.detector} finding={finding} />
          ))}
          <section className="card p-6">
            <h2 className="serif text-[28px] leading-tight">Provenance</h2>
            <p className="mt-3 text-sm">
              {result.provenance.c2pa === "not_checked"
                ? "File metadata has not been checked. This arrives in a later version."
                : result.provenance.c2pa}
            </p>
            <p className="mt-2 text-sm text-ink2">
              Metadata can be faked or stripped, so it is only one clue.
            </p>
          </section>
          <section className="card p-6">
            <h2 className="serif text-[28px] leading-tight">Warnings</h2>
            {Object.keys(warnings).length === 0 ? (
              <p className="mt-3 text-sm">None.</p>
            ) : (
              <ul className="mt-3 space-y-2 text-sm">
                {Object.entries(warnings).map(([code, message]) => (
                  <li key={code}>{message}</li>
                ))}
              </ul>
            )}
          </section>
        </aside>
      </div>

      <footer className="mono mt-10 flex flex-wrap gap-x-8 gap-y-1 border-t border-line pt-5 !normal-case !tracking-normal text-ink2">
        {result.findings.map((finding) => (
          <span key={finding.detector}>
            Model: {finding.model_name} {finding.model_version}
          </span>
        ))}
        <span>Analysis: {result.analysis_id}</span>
        <span>Created: {new Date(result.created_at).toLocaleString("en-IN")}</span>
        <span className="break-all">
          SHA-256: {result.input.sha256.slice(0, 8)}…{result.input.sha256.slice(-4)}
        </span>
      </footer>
    </div>
  );
}

function Finding({ finding }: { finding: DetectorResult }) {
  const [open, setOpen] = useState(false);
  return (
    <section className="card p-6" aria-label={DETECTOR_NAMES[finding.detector]}>
      <h2 className="serif text-[28px] leading-tight">{DETECTOR_NAMES[finding.detector]}</h2>
      <p className="mt-3">
        <StatusPill label={finding.label} />
      </p>
      <p className="mt-3 text-sm">
        Score band:{" "}
        <strong className="font-semibold">
          {band(finding.calibrated_probability, finding.detector)}
        </strong>
      </p>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="textlink mt-2 text-sm"
      >
        {open ? "Hide details" : "Show details"}
      </button>
      {open && (
        <dl className="mt-2 grid grid-cols-[1fr_auto] gap-x-4 gap-y-2 text-[13px]">
          <dt className="text-ink2">Calibrated probability</dt>
          <dd className="mono !normal-case !tracking-normal">
            {finding.calibrated_probability.toFixed(2)}
          </dd>
          <dt className="text-ink2">Prediction set</dt>
          <dd className="mono !normal-case !tracking-normal">{`{${finding.prediction_set.join(", ")}}`}</dd>
          <dt className="text-ink2">α</dt>
          <dd className="mono !normal-case !tracking-normal">{finding.alpha}</dd>
          <dt className="text-ink2">Unfamiliar input (OOD)</dt>
          <dd className="mono !normal-case !tracking-normal">{finding.ood_flag ? "Yes" : "No"}</dd>
        </dl>
      )}
    </section>
  );
}

function Evidence({ result, token }: { result: AnalysisResult; token: string }) {
  const evidence = result.findings.flatMap((finding) => finding.evidence ?? []);
  const segments = evidence.filter((item) => item.type === "segment");
  const frames = evidence.filter((item) => item.type === "frame");
  const spectrogram = evidence.find((item) => item.type === "spectrogram");
  const heatmap = evidence.find((item) => item.type === "heatmap");
  const { media_url, reference_url } = result.input;

  if (result.modality === "text" || result.status === "failed") return null;

  return (
    <section className="card p-5 md:p-6">
      <h2 className="serif text-[28px] leading-tight">Evidence</h2>
      <div className="mt-5">
        {result.modality === "image" && (
          <ImageEvidence imageUrl={media_url} heatmapUrl={heatmap?.url} token={token} />
        )}
        {result.modality === "video" && (
          <VideoEvidence videoUrl={media_url} frames={frames} token={token} />
        )}
        {(result.modality === "audio" || result.modality === "voice_check") && (
          <div className="space-y-8">
            {result.modality === "voice_check" && (
              <AudioEvidence title="Reference" audioUrl={reference_url} token={token} />
            )}
            <AudioEvidence
              title={result.modality === "voice_check" ? "Suspicious" : "Recording"}
              audioUrl={media_url}
              spectrogramUrl={spectrogram?.url}
              segments={segments}
              token={token}
            />
          </div>
        )}
      </div>
    </section>
  );
}

function Remove({ id, token }: { id: string; token: string }) {
  const navigate = useNavigate();
  const [confirming, setConfirming] = useState(false);
  const remove = useMutation({
    mutationFn: () => deleteAnalysis(id, token),
    onSuccess: () => {
      forget(id);
      navigate("/analyse");
    },
  });

  return confirming ? (
    <span className="flex flex-wrap items-center gap-3">
      <span className="text-sm">Delete the file and result for good? This cannot be undone.</span>
      <button className="btn btn-danger btn-s" onClick={() => remove.mutate()}>
        Yes, delete
      </button>
      <button className="textlink text-sm" onClick={() => setConfirming(false)}>
        Keep it
      </button>
      {remove.isError && <span role="alert">{remove.error.message}</span>}
    </span>
  ) : (
    <button className="btn btn-secondary btn-s" onClick={() => setConfirming(true)}>
      <Trash2 size={18} strokeWidth={1.5} aria-hidden="true" />
      Delete
    </button>
  );
}
