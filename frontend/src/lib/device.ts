/** Device tiers (frontend specification 6.4). Decides what each device gets. */
export type Tier = "a" | "b" | "c";

interface Nav extends Navigator {
  deviceMemory?: number;
  connection?: { saveData?: boolean };
}

function hasWebGL2(): boolean {
  try {
    return Boolean(document.createElement("canvas").getContext("webgl2"));
  } catch {
    return false;
  }
}

export function detectTier(search = window.location.search): Tier {
  const forced = new URLSearchParams(search).get("tier");
  if (forced === "a" || forced === "b" || forced === "c") return forced;
  const nav = navigator as Nav;
  const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (reduced || nav.connection?.saveData || !hasWebGL2()) return "c";
  const cores = nav.hardwareConcurrency ?? 2;
  const memory = nav.deviceMemory;
  if (window.innerWidth >= 1024 && (cores >= 6 || (memory ?? 0) >= 8)) return "a";
  if (cores >= 4 || (memory ?? 0) >= 4) return "b";
  return "c";
}
