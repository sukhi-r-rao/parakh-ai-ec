import type { components } from "./schema";

type Schemas = components["schemas"];
export type AnalysisResult = Schemas["AnalysisResult"];
export type CreateResponse = Schemas["CreateResponse"];
export type DetectorResult = Schemas["DetectorResult"];
export type JobStatus = Schemas["JobStatus"];
export type Label = Schemas["Label"];
export type Limits = Schemas["Limits"];
export type Modality = Schemas["Modality"];

/** An error in the API's format, with the message meant for users. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly code: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request(path: string, init: RequestInit = {}, token?: string): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) headers.set("X-Analysis-Token", token);
  let response: Response;
  try {
    response = await fetch(path, { ...init, headers });
  } catch {
    throw new ApiError("Could not reach Parakh AI. Check your connection.", "NETWORK", 0);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      body?.error?.message ?? "Something went wrong.",
      body?.error?.code ?? "UNKNOWN",
      response.status,
    );
  }
  return response;
}

const json = <T>(path: string, init?: RequestInit, token?: string) =>
  request(path, init, token).then((response) => response.json() as Promise<T>);

export const getLimits = () => json<Limits>("/api/v1/limits");

export function createAnalysis(route: string, body: FormData | { text: string }) {
  const init: RequestInit =
    body instanceof FormData
      ? { method: "POST", body }
      : {
          method: "POST",
          body: JSON.stringify(body),
          headers: { "Content-Type": "application/json" },
        };
  return json<CreateResponse>(`/api/v1/analyze/${route}`, init);
}

export const getJob = (jobId: string, token: string) =>
  json<JobStatus>(`/api/v1/jobs/${jobId}`, {}, token);

export const getAnalysis = (id: string, token: string) =>
  json<AnalysisResult>(`/api/v1/analyses/${id}`, {}, token);

export const deleteAnalysis = (id: string, token: string) =>
  request(`/api/v1/analyses/${id}`, { method: "DELETE" }, token);

export const getAsset = (url: string, token: string) =>
  request(url, {}, token).then((response) => response.blob());
