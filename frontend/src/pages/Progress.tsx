import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import { deleteAnalysis, getJob } from "../api/client";
import { analysisForJob, forget, tokenFor } from "../api/tokens";

const STAGES = [
  ["queued", "Queued"],
  ["decoding", "Reading the file"],
  ["preprocessing", "Preparing"],
  ["detecting", "Checking for indicators"],
  ["provenance", "Reading metadata"],
  ["deciding", "Deciding"],
  ["reporting", "Writing the result"],
  ["complete", "Complete"],
];

export default function Progress() {
  const jobId = useParams().id!;
  const navigate = useNavigate();
  const analysisId = analysisForJob(jobId);
  const token = analysisId ? tokenFor(analysisId) : null;

  const job = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => getJob(jobId, token!),
    enabled: token !== null,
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

  const current = STAGES.findIndex(([stage]) => stage === (job.data?.stage ?? "queued"));
  const progress = job.data?.progress_pct ?? 0;

  return (
    <section className="max-w-xl space-y-6">
      <h1 className="text-2xl font-semibold">Analysing</h1>
      <div
        role="progressbar"
        aria-label="Progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={progress}
        className="h-3 overflow-hidden rounded-full bg-slate-200"
      >
        <div className="h-full bg-accent transition-all" style={{ width: `${progress}%` }} />
      </div>
      <ol className="space-y-1">
        {STAGES.map(([stage, label], index) => (
          <li
            key={stage}
            aria-current={index === current ? "step" : undefined}
            className={index === current ? "font-semibold" : "text-slate-600"}
          >
            <span aria-hidden="true">{index < current ? "✔" : index === current ? "▶" : "○"} </span>
            {label}
          </li>
        ))}
      </ol>
      <button className="text-accent underline" onClick={() => cancel.mutate()}>
        Cancel and delete the upload
      </button>
      {cancel.isError && <p role="alert">{cancel.error.message}</p>}
    </section>
  );
}

function Problem({ message }: { message: string }) {
  return (
    <section className="max-w-xl space-y-4">
      <h1 className="text-2xl font-semibold">Something went wrong</h1>
      <p role="alert">{message}</p>
      <Link to="/analyse" className="text-accent underline">
        Try again
      </Link>
    </section>
  );
}
