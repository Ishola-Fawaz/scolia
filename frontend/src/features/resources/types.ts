import type { Author, CommunityRef } from "../posts/types";

export const CATEGORIES = ["notes", "slides", "past_questions", "paper", "dataset", "other"] as const;
export type Category = (typeof CATEGORIES)[number];
export const TITLE_MIN = 3;
export const TITLE_MAX = 200;
export const BODY_MAX = 5000;
/** What the library accepts (the server checks each file's contents, not just its name). */
export const ACCEPT = ".pdf,.docx,.pptx,.xlsx,.png,.jpg,.jpeg,.txt,.md,.markdown,.csv";

export type FileStatus = "checking" | "available" | "rejected" | "quarantined";

export type ResourceFile = {
  name: string;
  kind: string | null;
  size: number;
  /** Pages, slides or sheets. */
  pages: number | null;
  width: number | null;
  height: number | null;
  status: FileStatus;
  /** True once ClamAV scanned it; otherwise the file had Scolia's own checks only. */
  virus_scanned: boolean;
  /** The start of its text. */
  excerpt: string | null;
  /** Why it was refused. Only its uploader sees this. */
  problem: string | null;
};

export type Resource = {
  id: string;
  title: string;
  body: string;
  body_html: string;
  category: Category;
  community: CommunityRef | null;
  author: Author;
  status: "published" | "removed" | "deleted";
  created_at: string;
  edited_at: string | null;
  download_count: number;
  file: ResourceFile;
  viewer: { own: boolean; moderate: boolean; can_download: boolean };
};

export type ResourcePage = { items: Resource[]; next_cursor: string | null };

export type StorageInfo = { used: number; quota: number; max_file: number; enabled: boolean; virus_scanning: boolean };

export type Upload = { id: string; name: string; size: number };

/** "2.4 MB", "540 KB". */
export function formatSize(bytes: number, locale = "en"): string {
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1000 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const digits = unit >= 2 && value < 10 ? 1 : 0;
  return `${value.toLocaleString(locale, { maximumFractionDigits: digits })} ${units[unit]}`;
}

/** The short label on a file's tile. */
export function kindLabel(file: Pick<ResourceFile, "kind" | "name">): string {
  if (file.kind === "jpeg") return "JPG";
  if (file.kind === "markdown") return "MD";
  if (file.kind === "text") return "TXT";
  if (file.kind) return file.kind.toUpperCase();
  const dot = file.name.lastIndexOf(".");
  return dot > 0 ? file.name.slice(dot + 1, dot + 5).toUpperCase() : "FILE";
}
