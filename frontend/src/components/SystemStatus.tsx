import { useQuery } from "@tanstack/react-query";
import { fetchHealth } from "../api/health";

/** Live service state: the footer badge (specification 7.10). Icon-free dot plus words. */
export default function SystemStatus() {
  const { data, isPending, isError } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    refetchInterval: 60_000,
    refetchIntervalInBackground: false,
    retry: 1,
  });
  let text = "Checking";
  let tone = "bg-incon";
  if (isError) {
    text = "App offline";
    tone = "bg-ind";
  } else if (!isPending) {
    text = data.status === "ok" ? "App online" : "App online, some services down";
    tone = data.status === "ok" ? "bg-clear" : "bg-incon";
  }
  return (
    <p role="status" className="mono inline-flex items-center gap-2 !tracking-[0.06em]">
      <span className={`size-2 rounded-full ${tone}`} aria-hidden="true" />
      {text}
    </p>
  );
}
