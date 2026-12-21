import { useMutation, useQuery } from "@tanstack/react-query";
import { Check, Loader2 } from "lucide-react";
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
          <button className="abtn abtn-outline" onClick={() => location.reload()}>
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
    <section className="mx-auto max-w-xl pt-6 md:pt-16">
      <div className="panel p-6 md:p-8">
        <p className="text-xs font-semibold uppercase tracking-wider text-ink3">
          Checking your file
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight" aria-live="polite">
          {stage === "queued" ? "Waiting for a free worker…" : sentence}
        </h1>

        <div
          role="progressbar"
          aria-label="Progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
          className="mt-6 h-2 overflow-hidden rounded-full bg-sunken"
        >
          <div
            className="h-full rounded-full bg-gold transition-[width] duration-[var(--dur-4)] ease-[var(--ease-out)]"
            style={{ width: `${Math.max(4, progress)}%` }}
          />
        </div>
        <p className="mt-2 text-right text-xs text-ink2">{progress}%</p>

        <ol className="mt-4 space-y-1">
          {STAGES.map(([name, label], index) => {
            const done = index < current || job.data?.stage === "complete";
            const active = index === current && stage !== "queued" && !done;
            return (
              <li
                key={name}
                aria-current={active ? "step" : undefined}
                className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm ${
                  active ? "bg-sunken font-medium text-ink" : done ? "text-ink2" : "text-ink3"
                }`}
              >
                <span className="grid size-5 flex-none place-items-center">
                  {done ? (
                    <Check size={16} strokeWidth={2.5} className="text-clear" aria-hidden="true" />
                  ) : active ? (
                    <Loader2 size={16} className="spin text-gold" aria-hidden="true" />
                  ) : (
                    <span className="size-1.5 rounded-full bg-current" aria-hidden="true" />
                  )}
                </span>
                {label}
              </li>
            );
          })}
        </ol>

        {seconds > 60 && (
          <p className="mt-5 rounded-lg bg-goldsoft p-3 text-sm">
            This is taking longer than usual. Keep this page open; your result opens here when
            it&apos;s ready.
          </p>
        )}
        <div className="mt-6 flex justify-end border-t border-line pt-4">
          <button className="abtn abtn-ghost abtn-s" onClick={() => cancel.mutate()}>
            Cancel and delete the upload
          </button>
        </div>
        {cancel.isError && <p role="alert">{cancel.error.message}</p>}
      </div>
    </section>
  );
}

function Problem(props: { message: string; title?: string; action?: React.ReactNode }) {
  return (
    <section className="panel mx-auto mt-10 max-w-xl p-8">
      <h1 className="text-2xl font-semibold tracking-tight">
        {props.title ?? "Something went wrong"}
      </h1>
      <p role="alert" className="mt-3 text-ink2">
        {props.message}
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        {props.action}
        <Link to="/analyse" className="abtn abtn-primary">
          Check a different file
        </Link>
      </div>
    </section>
  );
}
