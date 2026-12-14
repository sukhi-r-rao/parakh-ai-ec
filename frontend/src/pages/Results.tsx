import { useMutation, useQuery } from "@tanstack/react-query";
import { lazy, Suspense, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  deleteAnalysis,
  getAnalysis,
  type AnalysisResult,
  type DetectorResult,
} from "../api/client";
import { forget, tokenFor } from "../api/tokens";
import {
  band,
  DETECTOR_NAMES,
  DISCLAIMER,
  LABELS,
  TEXT_WARNING,
  VOICE_ADVICE,
} from "../lib/labels";

// The viewers carry the chart and waveform libraries, so load them only when needed.
const ImageEvidence = lazy(() => import("../components/evidence/ImageEvidence"));
const AudioEvidence = lazy(() => import("../components/evidence/AudioEvidence"));
const VideoEvidence = lazy(() => import("../components/evidence/VideoEvidence"));

const card = "rounded-card border border-slate-200 bg-white p-6";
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
      <section className="space-y-4">
        <h1 className="text-2xl font-semibold">Result not available</h1>
        <p role="alert">
          {result.error?.message ??
            "A result can only be opened in the browser tab that created it, for 24 hours."}
        </p>
        <Link to="/analyse" className="text-accent underline">
          Analyse a file
        </Link>
      </section>
    );
  }
  if (result.isPending) return <div className="h-64 animate-pulse rounded-card bg-slate-200" />;
  return <Report result={result.data} token={token} />;
}

export function headline(result: AnalysisResult): { text: string; icon: string; tone: string } {
  const label = LABELS[result.overall.label];
  if (result.modality === "voice_check") {
    // Only a detection is coloured: a green card would reassure someone facing a scam.
    const tone =
      result.overall.label === "indicators_detected" ? label.tone : LABELS.inconclusive.tone;
    const icon = result.overall.label === "indicators_detected" ? label.icon : "ℹ";
    return { text: result.overall.summary, icon, tone };
  }
  if (result.overall.disagreement) {
    const parts = result.findings
      .filter((finding) => finding.label === "indicators_detected")
      .map((finding) => PARTS[finding.detector] ?? finding.detector);
    return { ...label, text: `${label.text} in ${parts.join(" and ")}` };
  }
  return label;
}

export function Report({ result, token }: { result: AnalysisResult; token: string }) {
  const shown = headline(result);
  const warnings = result.warning_messages ?? {};
  const mock = "mock_result" in warnings;
  const voice = result.modality === "voice_check";

  return (
    <div className="space-y-6">
      {mock && (
        <p role="alert" className="rounded-card border-2 border-amber-600 bg-amber-100 p-4">
          <strong>Demonstration only.</strong> No model has analysed this file. The result below is
          made up to show how the screens work. Do not rely on it.
        </p>
      )}

      <section aria-label="Assessment" className={`rounded-card border-2 p-6 ${shown.tone}`}>
        <h1 className="text-2xl font-semibold">
          <span aria-hidden="true">{shown.icon} </span>
          {shown.text}
        </h1>
        {!voice && <p className="mt-2">{result.overall.summary}</p>}
        <p className="mt-4 text-sm">{DISCLAIMER}</p>
      </section>

      {result.modality === "text" && (
        <p className="rounded-card border border-slate-500 bg-white p-4 font-semibold">
          Low reliability. {TEXT_WARNING}
        </p>
      )}
      {voice && <p className="rounded-card border border-accent bg-white p-4">{VOICE_ADVICE}</p>}

      {result.findings.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {result.findings.map((finding) => (
            <Finding key={finding.detector} finding={finding} />
          ))}
        </div>
      )}

      <Suspense fallback={<div className="h-48 animate-pulse rounded-card bg-slate-200" />}>
        <Evidence result={result} token={token} />
      </Suspense>

      <div className="grid gap-4 md:grid-cols-2">
        <section className={card}>
          <h2 className="mb-2 font-semibold">Provenance</h2>
          <p className="text-sm">
            {result.provenance.c2pa === "not_checked"
              ? "File metadata has not been checked. This arrives in a later version."
              : result.provenance.c2pa}
          </p>
        </section>
        <section className={card}>
          <h2 className="mb-2 font-semibold">Warnings</h2>
          {Object.keys(warnings).length === 0 ? (
            <p className="text-sm">None.</p>
          ) : (
            <ul className="list-disc pl-4 text-sm">
              {Object.entries(warnings).map(([code, message]) => (
                <li key={code}>{message}</li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className={`${card} text-sm`}>
        <h2 className="mb-2 font-semibold">File and models</h2>
        <p className="break-all">
          {result.input.filename_display}, {result.input.size_bytes.toLocaleString("en-IN")} bytes
          {result.input.duration_s ? `, ${result.input.duration_s} seconds` : ""}
        </p>
        {result.findings.map((finding) => (
          <p key={finding.detector}>
            {finding.model_name} {finding.model_version}
          </p>
        ))}
      </section>

      <Remove id={result.analysis_id} token={token} />
    </div>
  );
}

function Finding({ finding }: { finding: DetectorResult }) {
  const label = LABELS[finding.label];
  return (
    <section className={card} aria-label={DETECTOR_NAMES[finding.detector]}>
      <h2 className="mb-2 font-semibold">{DETECTOR_NAMES[finding.detector]}</h2>
      <p className={`inline-block rounded-lg border px-3 py-1 text-sm ${label.tone}`}>
        <span aria-hidden="true">{label.icon} </span>
        {label.text}
      </p>
      <p className="mt-3 text-sm">
        Score: {band(finding.calibrated_probability, finding.detector)}
      </p>
      <details className="mt-1 text-sm">
        <summary className="cursor-pointer">Details</summary>
        <p>Calibrated score from 0 to 1: {finding.calibrated_probability.toFixed(2)}</p>
      </details>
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
    <section className={card}>
      <h2 className="mb-4 font-semibold">Evidence</h2>
      {result.modality === "image" && (
        <ImageEvidence imageUrl={media_url} heatmapUrl={heatmap?.url} token={token} />
      )}
      {result.modality === "video" && (
        <VideoEvidence videoUrl={media_url} frames={frames} token={token} />
      )}
      {(result.modality === "audio" || result.modality === "voice_check") && (
        <div className="space-y-6">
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
  const button = "rounded-lg border border-red-700 px-4 py-2 text-sm text-red-800";

  return (
    <div className="flex flex-wrap items-center gap-3">
      {confirming ? (
        <>
          <span className="text-sm">Delete the file and result for good?</span>
          <button className={button} onClick={() => remove.mutate()}>
            Yes, delete
          </button>
          <button className="text-sm underline" onClick={() => setConfirming(false)}>
            Keep it
          </button>
        </>
      ) : (
        <button className={button} onClick={() => setConfirming(true)}>
          Delete
        </button>
      )}
      {remove.isError && <span role="alert">{remove.error.message}</span>}
    </div>
  );
}
