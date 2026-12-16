import { useMutation, useQuery } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import { deleteAnalysis, getJob } from "../api/client";
import { analysisForJob, forget, tokenFor } from "../api/tokens";

// The six stages of specification 10.2, with the queue and the finish around them.
const STAGES = [
  ["decoding", "Decoding", "Reading the file…"],
  ["preprocessing", "Preprocessing", "Preparing the file…"],
  ["detecting", "Detecting", "Examining each part…"],
  ["provenance", "Provenance", "Checking provenance data…"],
  ["deciding", "Deciding", "Weighing the evidence…"],
  ["reporting", "Reporting", "Writing your report…"],
] as const;

export default function Progress() {
  const jobId = useParams().id!;
  const navigate = useNavigate();
  const analysisId = analysisForJob(jobId);
  const token = analysisId ? tokenFor(analysisId) : null;
  const [started] = useState(() => Date.now());
  const [now, setNow] = useState(started);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 5000);
    return () => clearInterval(timer);
  }, []);
  const seconds = (now - started) / 1000;
  const stalled = seconds > 300;

  const job = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => getJob(jobId, token!),
    enabled: token !== null && !stalled,
    refetchInterval: ({ state }) =>
      state.data?.status === "complete" || state.data?.status === "failed" ? false : 2000,
  });
  const cancel = useMutation({
    mutationFn: () => deleteAnalysis(analysisId!, token!),
    onSuccess: () => {
      forget(analysisId!);
      navigate("/analyse");
    },
  });

  if (!token || (job.isError && !job.data)) {
    return (
      <Problem
        message={
          job.error?.message ?? "This job can only be followed in the browser tab that started it."
        }
      />
    );
  }
  if (job.data?.status === "complete") {
    return <Navigate to={`/results/${analysisId}`} replace />;
  }
  if (job.data?.status === "failed") {
    return <Problem message="The analysis failed. Your file was not analysed." />;
  }
  if (stalled) {
    return (
      <Problem
        title="This is taking much longer than expected."
        message="You can check again, or start over with the same file."
        action={
          <button className="btn btn-secondary btn-s" onClick={() => location.reload()}>
            Check again
          </button>
        }
      />
    );
  }

  const stage = job.data?.stage ?? "queued";
  const current = Math.max(
    0,
    STAGES.findIndex(([name]) => name === stage),
  );
  const progress = job.data?.progress_pct ?? 0;
  const sentence = STAGES[current][2];

  return (
    <section className="mx-auto max-w-2xl py-12 md:py-24">
      <p className="mono eyebrow">Checking your file</p>
      <h1 className="serif mt-4 text-[clamp(34px,5vw,56px)] leading-[1.05]" aria-live="polite">
        {stage === "queued" ? "Waiting for a free worker…" : sentence}
      </h1>

      <div
        role="progressbar"
        aria-label="Progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={progress}
        className="relative mt-16 h-px bg-line"
      >
        <div
          className="absolute inset-y-[-1px] left-0 h-[3px] bg-gold transition-[width] duration-[var(--dur-4)] ease-[var(--ease-out)]"
          style={{ width: `${progress}%` }}
        />
      </div>
      <ol className="mt-6 grid grid-cols-3 gap-y-4 md:grid-cols-6">
        {STAGES.map(([name, label], index) => {
          const done = index < current || job.data?.stage === "complete";
          return (
            <li
              key={name}
              aria-current={index === current && stage !== "queued" ? "step" : undefined}
              className={`mono flex items-center gap-1.5 !tracking-[0.04em] ${
                index === current ? "text-ink" : "text-ink2"
              } ${index === current && stage !== "queued" ? "animate-pulse" : ""}`}
            >
              {done ? (
                <Check size={14} strokeWidth={2} className="text-gold" aria-hidden="true" />
              ) : null}
              {label}
            </li>
          );
        })}
      </ol>
      {seconds > 60 && (
        <p className="mt-10 text-ink2">
          This is taking longer than usual. Keep this page open; your result opens here when
          it&apos;s ready.
        </p>
      )}
      <button className="textlink mt-10 text-ink2" onClick={() => cancel.mutate()}>
        Cancel and delete the upload
      </button>
      {cancel.isError && <p role="alert">{cancel.error.message}</p>}
    </section>
  );
}

function Problem(props: { message: string; title?: string; action?: React.ReactNode }) {
  return (
    <section className="mx-auto max-w-xl space-y-5 py-16">
      <h1 className="serif text-4xl">{props.title ?? "Something went wrong"}</h1>
      <p role="alert" className="text-ink2">
        {props.message}
      </p>
      <div className="flex flex-wrap gap-3">
        {props.action}
        <Link to="/analyse" className="btn btn-primary btn-s">
          Check a different file
        </Link>
      </div>
    </section>
  );
}
