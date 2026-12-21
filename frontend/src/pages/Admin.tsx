import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { Boxes, Inbox, LockKeyhole, Server } from "lucide-react";
import EmptyState from "../components/EmptyState";
import { kindOf } from "../lib/kinds";
import { getAdminStatus, getFeedback, setFeedbackStatus } from "../api/client";
import { maySignIn, useSession } from "../api/session";

const date = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });
const select = "field !w-auto";
const TONE: Record<string, string> = {
  new: "text-ind",
  reviewed: "text-clear",
  added_to_dataset: "text-clear",
  dismissed: "text-ink2",
};
const SERVICES: Record<string, string> = {
  database: "Database",
  redis: "Queue",
  worker_fast: "Fast worker",
  worker_heavy: "Heavy worker",
};
const STATUSES = [
  ["reviewed", "Reviewed"],
  ["added_to_dataset", "Add to dataset"],
  ["dismissed", "Dismiss"],
] as const;

/** `/admin`: model versions, service health and the feedback queue. Administrators only. */
export default function Admin() {
  const session = useSession();
  const client = useQueryClient();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const [verdict, setVerdict] = useState("");
  const allowed = session !== null;
  const info = useQuery({
    queryKey: ["admin-status", session?.email],
    queryFn: getAdminStatus,
    enabled: allowed,
    retry: false,
  });
  const queue = useQuery({
    queryKey: ["admin-feedback", session?.email, page, status, verdict],
    queryFn: () => getFeedback(page, status, verdict),
    enabled: allowed && !info.isError,
    placeholderData: keepPreviousData,
    retry: false,
  });
  const change = useMutation({
    mutationFn: ({ id, to }: { id: string; to: string }) => setFeedbackStatus(id, to),
    onSuccess: () => client.invalidateQueries({ queryKey: ["admin-feedback"] }),
  });

  if ((!session && !maySignIn()) || info.error)
    return (
      <div className="panel mx-auto mt-10 max-w-2xl">
        <EmptyState
          page
          icon={LockKeyhole}
          title={session ? "Administrators only" : "Sign in as an administrator"}
          body={info.error?.message ?? "This page is for the people who run Parakh AI."}
        >
          {session ? (
            <Link to="/analyse" className="abtn abtn-primary">
              New check
            </Link>
          ) : (
            <Link to="/login" className="abtn abtn-primary">
              Sign in
            </Link>
          )}
        </EmptyState>
      </div>
    );

  const items = queue.data?.items ?? [];
  const total = queue.data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / 20));
  const services = Object.entries(info.data?.services ?? {});
  const models = info.data?.models ?? [];
  const up = services.filter(([, state]) => state === "ok").length;
  const installed = models.filter((model) => model.installed).length;
  const kpis = [
    {
      label: "Services running",
      value: info.data ? `${up} of ${services.length}` : null,
      tone: up === services.length ? "bg-clear" : "bg-ind",
    },
    {
      label: "Models installed",
      value: info.data ? `${installed} of ${models.length}` : null,
      tone: installed === models.length ? "bg-clear" : "bg-incon",
    },
    { label: "Feedback reports", value: queue.data ? String(total) : null, tone: "bg-gold" },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Admin</h1>
        <p className="mt-1 text-sm text-ink2">
          Service health, installed models and user feedback.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {kpis.map((kpi) => (
          <div key={kpi.label} className="panel p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-ink3">{kpi.label}</p>
            {kpi.value === null ? (
              <div className="skeleton mt-3 h-9 w-24" />
            ) : (
              <p className="mt-2 flex items-center gap-3 text-3xl font-semibold tracking-tight">
                <span className={`size-2.5 rounded-full ${kpi.tone}`} aria-hidden="true" />
                {kpi.value}
              </p>
            )}
          </div>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <section className="panel" aria-label="Services">
          <h2 className="flex items-center gap-2 border-b border-line px-5 py-4 text-sm font-semibold">
            <Server size={16} strokeWidth={1.75} aria-hidden="true" /> Services
          </h2>
          <ul className="divide-y divide-line">
            {info.isPending && <li className="skeleton m-5 h-24" />}
            {services.map(([key, state]) => (
              <li key={key} className="flex items-center justify-between px-5 py-3.5 text-sm">
                {SERVICES[key] ?? key}
                <span className={`badge ${state === "ok" ? "text-clear" : "text-ind"}`}>
                  {state === "ok" ? "Running" : "Down"}
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="panel overflow-hidden" aria-label="Models">
          <h2 className="flex items-center gap-2 border-b border-line px-5 py-4 text-sm font-semibold">
            <Boxes size={16} strokeWidth={1.75} aria-hidden="true" /> Models
          </h2>
          {info.isPending ? (
            <div className="skeleton m-5 h-32" />
          ) : (
            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Task</th>
                    <th scope="col">Model</th>
                    <th scope="col">Version</th>
                    <th scope="col">State</th>
                  </tr>
                </thead>
                <tbody>
                  {models.map((model) => (
                    <tr key={model.name}>
                      <td className="whitespace-nowrap font-medium">{model.task}</td>
                      <td className="max-w-[300px] break-words text-ink2">
                        {model.name}
                        <span className="block text-xs text-ink3">
                          {model.source}
                          {model.licence ? ` · ${model.licence}` : ""}
                        </span>
                      </td>
                      <td className="whitespace-nowrap font-mono text-xs">{model.version}</td>
                      <td>
                        <span className={`badge ${model.installed ? "text-clear" : "text-ink2"}`}>
                          {model.installed ? "Installed" : "Not installed"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <section className="panel overflow-hidden" aria-label="Feedback">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold">
            <Inbox size={16} strokeWidth={1.75} aria-hidden="true" /> Feedback
          </h2>
          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Filter by status"
              className={select}
              value={status}
              onChange={(event) => (setStatus(event.target.value), setPage(1))}
            >
              <option value="">Any status</option>
              <option value="new">New</option>
              <option value="reviewed">Reviewed</option>
              <option value="added_to_dataset">In dataset</option>
              <option value="dismissed">Dismissed</option>
            </select>
            <select
              aria-label="Filter by verdict"
              className={select}
              value={verdict}
              onChange={(event) => (setVerdict(event.target.value), setPage(1))}
            >
              <option value="">Any verdict</option>
              <option value="wrong">Said wrong</option>
              <option value="right">Said right</option>
            </select>
          </div>
        </div>
        {(queue.error || change.error) && (
          <p role="alert" className="m-5 rounded-xl bg-goldsoft p-3 text-sm text-ind">
            {(queue.error ?? change.error)!.message}
          </p>
        )}
        {queue.isPending ? (
          <div className="skeleton m-5 h-32" />
        ) : items.length === 0 ? (
          <EmptyState
            icon={Inbox}
            title="Nothing here"
            body="Reports sent from a result page appear here for review."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Report</th>
                  <th scope="col">Type</th>
                  <th scope="col">Status</th>
                  <th scope="col">Date</th>
                  <th scope="col">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id} className="align-top">
                    <td className="max-w-[360px]">
                      <p className="font-medium">
                        Said the result was {item.verdict}
                        <span className="font-normal text-ink2">
                          {" "}
                          ({item.overall_label ?? "no label"})
                        </span>
                      </p>
                      {item.comment && (
                        <p className="mt-1 whitespace-pre-wrap text-ink2">{item.comment}</p>
                      )}
                      <p className="mt-1 text-xs text-ink3">
                        {item.allow_training
                          ? "File may be used to improve detection."
                          : "File not allowed for training."}{" "}
                        · {item.signed_in ? "Signed in" : "Anonymous"}
                      </p>
                    </td>
                    <td className="whitespace-nowrap text-ink2">
                      {kindOf(item.modality ?? "").label}
                    </td>
                    <td>
                      <span className={`badge ${TONE[item.status] ?? ""}`}>
                        {item.status.replace(/_/g, " ")}
                      </span>
                    </td>
                    <td className="whitespace-nowrap text-ink2">
                      {date.format(new Date(item.created_at))}
                    </td>
                    <td>
                      <span className="flex flex-wrap justify-end gap-2">
                        {STATUSES.map(([to, name]) => (
                          <button
                            key={to}
                            className="abtn abtn-outline abtn-s"
                            disabled={
                              change.isPending ||
                              item.status === to ||
                              (to === "added_to_dataset" && !item.allow_training)
                            }
                            onClick={() => change.mutate({ id: item.id, to })}
                          >
                            {name}
                          </button>
                        ))}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {total > 20 && (
          <div className="flex items-center justify-between border-t border-line px-5 py-3 text-[13px] text-ink2">
            <span>
              Page {page} of {pages}
            </span>
            <span className="flex gap-2">
              <button
                className="abtn abtn-outline abtn-s"
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
              >
                Newer
              </button>
              <button
                className="abtn abtn-outline abtn-s"
                disabled={page >= pages}
                onClick={() => setPage(page + 1)}
              >
                Older
              </button>
            </span>
          </div>
        )}
      </section>
    </div>
  );
}
