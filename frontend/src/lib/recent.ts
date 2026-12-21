import { useSyncExternalStore } from "react";

/** Checks made in this browser tab by someone who is not signed in (the tab's own memory). */
export interface Recent {
  id: string;
  name: string;
  modality: string;
  at: number;
}

const KEY = "recent-checks";
const listeners = new Set<() => void>();
let raw: string | null = null;
let parsed: Recent[] = [];

function read(): Recent[] {
  let now: string | null;
  try {
    now = sessionStorage.getItem(KEY);
  } catch {
    return parsed;
  }
  if (now !== raw) {
    raw = now;
    try {
      parsed = now ? (JSON.parse(now) as Recent[]) : [];
    } catch {
      parsed = [];
    }
  }
  return parsed;
}

function write(next: Recent[]) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(next.slice(0, 20)));
  } catch {
    /* no storage: the list simply stays empty */
  }
  listeners.forEach((listener) => listener());
}

export const addRecent = (item: Recent) =>
  write([item, ...read().filter((other) => other.id !== item.id)]);
export const removeRecent = (id: string) => write(read().filter((item) => item.id !== id));

export function useRecent(): Recent[] {
  return useSyncExternalStore((listener) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  }, read);
}
