import { useQuery } from "@tanstack/react-query";
import { fetchHealth } from "../api/health";

/** Live service state. Every state has an icon and text, never colour alone. */
export default function SystemStatus() {
  const { data, isPending, isError } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    refetchInterval: 30_000,
    retry: 1,
  });

  let icon = "○";
  let text = "Checking service";
  if (isError) {
    icon = "✕";
    text = "Service unavailable";
  } else if (!isPending) {
    icon = data.status === "ok" ? "✓" : "!";
    text = data.status === "ok" ? "All services running" : "Some services are unavailable";
  }

  return (
    <p role="status">
      <span aria-hidden="true">{icon} </span>
      {text}
    </p>
  );
}
