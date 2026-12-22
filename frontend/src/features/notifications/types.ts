import type { Author } from "../posts/types";

export type NotificationKind = "post_reply" | "comment_reply" | "answer" | "answer_accepted" | "follow";

export type Notification = {
  id: string;
  kind: NotificationKind;
  created_at: string;
  read: boolean;
  actor: Author;
  post_id: string | null;
  comment_id: string | null;
  question_id: string | null;
  answer_id: string | null;
  /** The opening words of the reply, or the question's title. */
  excerpt: string | null;
};

export type NotificationPage = { items: Notification[]; next_cursor: string | null };

export type Preferences = { replies: boolean; answers: boolean; accepted: boolean; follows: boolean };
