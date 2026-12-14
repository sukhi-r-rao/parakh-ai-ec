/** Anonymous access tokens, kept for this browser tab only (specification section 17). */

export function remember(analysisId: string, jobId: string, token: string): void {
  sessionStorage.setItem(`token:${analysisId}`, token);
  sessionStorage.setItem(`job:${jobId}`, analysisId);
}

export const tokenFor = (analysisId: string) => sessionStorage.getItem(`token:${analysisId}`);

export const analysisForJob = (jobId: string) => sessionStorage.getItem(`job:${jobId}`);

export const forget = (analysisId: string) => sessionStorage.removeItem(`token:${analysisId}`);
