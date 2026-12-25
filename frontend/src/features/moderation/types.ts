export type TargetType = "post" | "comment" | "question" | "answer" | "resource" | "user";

export type Report = {
  id: string;
  target_type: TargetType;
  target_id: string;
  reason: string;
  details: string | null;
  created_at: string;
  reporter: string;
  target_author: string | null;
  target_excerpt: string | null;
  target_status: string;
  post_id: string | null;
  question_id: string | null;
  resource_id?: string | null;
  open_reports_on_target: number;
};

export type Appeal = {
  status: "open" | "upheld" | "overturned";
  reason: string;
  created_at: string;
  decision_note: string | null;
  decided_at: string | null;
};

/** A decision as the member it affects sees it: the moderator isn't named. */
export type Decision = {
  id: string;
  action: "remove" | "suspend" | "takedown";
  target_type: TargetType;
  excerpt: string | null;
  note: string | null;
  /** Set when a community's own moderators decided. */
  community: string | null;
  created_at: string;
  can_appeal: boolean;
  appeal: Appeal | null;
  /** For takedowns after a copyright notice: appealed with a counter-notice instead. */
  copyright?: {
    claimant: string;
    work: string;
    counter_notice: { created_at: string } | null;
    restored: boolean;
    can_counter: boolean;
  } | null;
};

export type AppealQueueItem = {
  id: string;
  reason: string;
  created_at: string;
  appellant: string | null;
  decision: Decision;
  decided_by: string | null;
  own_decision: boolean;
};

export const LOG_ACTIONS = [
  "remove",
  "dismiss",
  "suspend",
  "close",
  "restore",
  "unsuspend",
  "add_moderator",
  "remove_moderator",
  "takedown",
] as const;

export type LogEntry = {
  id: string;
  created_at: string;
  action: (typeof LOG_ACTIONS)[number];
  moderator: string | null;
  community: string | null;
  target_type: TargetType;
  target_id: string;
  target_summary: string | null;
  note: string | null;
  report_reason: string | null;
  appeal: Appeal | null;
};

export type LogPage = { items: LogEntry[]; next_cursor: string | null };

export const NOTE_MAX = 500;
export const REASON_MIN = 10;
export const REASON_MAX = 1000;
