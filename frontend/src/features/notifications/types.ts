import type { Author } from "../posts/types";

export type NotificationKind =
  | "post_reply"
  | "comment_reply"
  | "answer"
  | "answer_accepted"
  | "follow"
  | "content_removed"
  | "appeal_upheld"
  | "appeal_overturned"
  | "copyright_removed"
  | "copyright_restored";

/** Moderation notices come from no one by name, and lead to the decision. */
export const MODERATION_KINDS: readonly NotificationKind[] = [
  "content_removed",
  "appeal_upheld",
  "appeal_overturned",
  "copyright_removed",
  "copyright_restored",
];

export type Notification = {
  id: string;
  kind: NotificationKind;
  created_at: string;
  read: boolean;
  actor: Author | null;
  post_id: string | null;
  comment_id: string | null;
  question_id: string | null;
  answer_id: string | null;
  /** The opening words of the reply, or the question's title. */
  excerpt: string | null;
  /** Moderation notices: the decision, and what it was about. */
  action_id?: string | null;
  target_type?: "post" | "comment" | "question" | "answer" | "resource" | "user" | null;
};

export type NotificationPage = { items: Notification[]; next_cursor: string | null };

export type Preferences = { replies: boolean; answers: boolean; accepted: boolean; follows: boolean };
