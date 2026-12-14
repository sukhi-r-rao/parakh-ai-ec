export interface Health {
  status: "ok" | "degraded";
  components: Record<string, "ok" | "down">;
}

export async function fetchHealth(): Promise<Health> {
  const response = await fetch("/api/v1/health");
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }
  return (await response.json()) as Health;
}
