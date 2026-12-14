/** Client-side checks. The server repeats and extends all of them. */

export interface FileRule {
  extensions: string[];
  max_bytes: number;
}

export function fileProblem(file: File, rule: FileRule): string | null {
  const extension = file.name.split(".").pop()?.toLowerCase() ?? "";
  if (!rule.extensions.includes(extension)) {
    return `Choose a ${rule.extensions.map((item) => `.${item}`).join(", ")} file.`;
  }
  if (file.size === 0) return "This file is empty.";
  if (file.size > rule.max_bytes) {
    return `This file is larger than ${Math.round(rule.max_bytes / 1024 ** 2)} MB.`;
  }
  return null;
}

export const countWords = (text: string) => text.split(/\s+/).filter(Boolean).length;
