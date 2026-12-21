import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ChevronLeft,
  ChevronRight,
  History as HistoryIcon,
  LockKeyhole,
  Trash2,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";
import { deleteAnalysis, getHistory } from "../api/client";
import { maySignIn, useSession } from "../api/session";
import EmptyState from "../components/EmptyState";
import StatusIcon from "../components/StatusIcon";
import { KINDS, kindOf } from "../lib/kinds";
import { LABELS } from "../lib/labels";

const date = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium" });
const FILTERS = [["all", "All"], ...Object.entries(KINDS).map(([id, k]) => [id, k.label])] as const;

/** `/history`: the signed-in person's past checks, in a table, to open or delete. */
export default function History() {
  const session = useSession();
  const client = useQueryClient();
  const [page, setPage] = useState(1);
  const [kind, setKind] = useState("all");
  const [confirming, setConfirming] = useState<string | null>(null);
  const history = useQuery({
    queryKey: ["history", session?.email, page],
    queryFn: () => getHistory(page),
    enabled: session !== null,
    placeholderData: keepPreviousData,
    refetchOnMount: "always",
  });
  const remove = useMutation({
    mutationFn: (id: string) => deleteAnalysis(id, ""),
    onSuccess: () => {
      setConfirming(null);
      void client.invalidateQueries({ queryKey: ["history"] });
    },
  });
  const all = history.data?.items;
  const items = useMemo(
    () => (all ?? []).filter((item) => kind === "all" || item.modality === kind),
    [all, kind],
  );

  if (!session && !maySignIn())
    return (
      <div className="panel mx-auto mt-10 max-w-2xl">
        <EmptyState
          page
          icon={LockKeyhole}
          title="Sign in to see your history"
          body="Checks made while signed in are kept here, so you can reopen a result or download its report on any visit."
        >
          <Link to="/login" className="abtn abtn-primary">
            Sign in
          </Link>
          <Link to="/register" className="abtn abtn-outline">
            Sign up
          </Link>
        </EmptyState>
      </div>
    );

  const total = history.data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / 20));
  const first = total === 0 ? 0 : (page - 1) * 20 + 1;

  return (
    <div className="mx-auto max-w-5xl">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">History</h1>
          <p className="mt-1 max-w-[60ch] text-sm text-ink2">
            Uploaded files are deleted after 24 hours. Results stay until you delete them.
          </p>
        </div>
        <Link to="/analyse" className="abtn abtn-primary">
          New check
        </Link>
      </div>

      <div
        className="scroll-thin mt-6 flex gap-2 overflow-x-auto pb-1"
        role="group"
        aria-label="Filter by type"
      >
        {FILTERS.map(([id, label]) => (
          <button
            key={id}
            type="button"
            className="chip"
            aria-pressed={kind === id}
            onClick={() => setKind(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {(history.error || remove.error) && (
        <p role="alert" className="mt-4 rounded-xl bg-goldsoft p-4 text-sm text-ind">
          {(history.error ?? remove.error)!.message}
        </p>
      )}

      <div className="panel mt-4 overflow-hidden">
        {history.isPending && !history.error ? (
          <div className="space-y-3 p-5" aria-busy="true">
            {[0, 1, 2, 3].map((n) => (
              <div key={n} className="skeleton h-12" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            icon={HistoryIcon}
            title={kind === "all" ? "No checks yet" : "No checks of this type"}
            body={
              kind === "all"
                ? "Upload a voice note, photo, video or some text and the result will be saved here."
                : "Try another filter, or run a new check."
            }
          >
            <Link to="/analyse" className="abtn abtn-primary">
              New check
            </Link>
          </EmptyState>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">File</th>
                  <th scope="col" className="hidden xl:table-cell">
                    Type
                  </th>
                  <th scope="col">Result</th>
                  <th scope="col">Date</th>
                  <th scope="col" className="text-right">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const label = item.label ? LABELS[item.label] : null;
                  const name = item.modality === "text" ? "Pasted text" : item.filename;
                  const { icon: Icon, label: type } = kindOf(item.modality);
                  const asking = confirming === item.analysis_id;
                  return (
                    <tr key={item.analysis_id}>
                      <td className="max-w-[240px]">
                        <span className="flex items-center gap-3">
                          <span className="grid size-9 flex-none place-items-center rounded-lg bg-sunken text-ink2">
                            <Icon size={17} strokeWidth={1.5} aria-hidden="true" />
                          </span>
                          {item.status === "complete" ? (
                            <Link
                              to={`/results/${item.analysis_id}`}
                              className="truncate font-medium hover:underline"
                            >
                              {name || type}
                            </Link>
                          ) : (
                            <span className="truncate font-medium">{name || type}</span>
                          )}
                        </span>
                      </td>
                      <td className="hidden whitespace-nowrap text-ink2 xl:table-cell">{type}</td>
                      <td>
                        {label ? (
                          <span className={`badge ${label.tone}`}>
                            <StatusIcon label={item.label!} size={14} />
                            {label.text}
                          </span>
                        ) : (
                          <span className="badge text-ink2">
                            {item.status === "failed" ? "Failed" : "In progress"}
                          </span>
                        )}
                      </td>
                      <td
                        className="whitespace-nowrap text-ink2"
                        title={new Date(item.created_at).toLocaleString("en-IN")}
                      >
                        {date.format(new Date(item.created_at))}
                      </td>
                      <td>
                        <span className="flex justify-end gap-2">
                          {item.status === "complete" && (
                            <Link
                              to={`/results/${item.analysis_id}`}
                              className="abtn abtn-outline abtn-s"
                            >
                              Open
                            </Link>
                          )}
                          <button
                            type="button"
                            className={`abtn abtn-s ${asking ? "abtn-danger" : "abtn-ghost"}`}
                            disabled={remove.isPending}
                            onClick={() =>
                              asking
                                ? remove.mutate(item.analysis_id)
                                : setConfirming(item.analysis_id)
                            }
                            onBlur={() => setConfirming(null)}
                            aria-label={`${asking ? "Confirm delete of" : "Delete"} ${name || type}`}
                          >
                            <Trash2 size={14} strokeWidth={1.75} aria-hidden="true" />
                            {asking ? "Confirm" : <span className="sr-only">Delete</span>}
                          </button>
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        {total > 0 && (
          <div className="flex items-center justify-between gap-4 border-t border-line px-5 py-3 text-[13px] text-ink2">
            <span>
              Showing {first}–{Math.min(page * 20, total)} of {total}
            </span>
            <span className="flex items-center gap-2">
              <button
                type="button"
                className="abtn abtn-outline abtn-s"
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
                aria-label="Newer checks"
              >
                <ChevronLeft size={15} />
              </button>
              Page {page} of {pages}
              <button
                type="button"
                className="abtn abtn-outline abtn-s"
                disabled={page >= pages}
                onClick={() => setPage(page + 1)}
                aria-label="Older checks"
              >
                <ChevronRight size={15} />
              </button>
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
