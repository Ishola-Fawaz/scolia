import type { Author, CommunityRef } from "../posts/types";

export type ContentViewer = { vote: -1 | 0 | 1; own: boolean; moderate?: boolean };

export type Question = {
  id: string;
  title: string;
  author: Author;
  community: CommunityRef | null;
  status: "published" | "removed" | "deleted";
  body: string;
  body_html: string;
  score: number;
  answer_count: number;
  accepted_answer_id: string | null;
  created_at: string;
  edited_at: string | null;
  viewer: ContentViewer;
};

export type Answer = {
  id: string;
  question_id: string;
  author: Author | null;
  status: "published" | "removed" | "deleted" | "hidden";
  body: string;
  body_html: string;
  score: number;
  accepted: boolean;
  created_at: string;
  edited_at: string | null;
  viewer: ContentViewer;
};

export type QuestionDetail = Question & { answers: Answer[] };
export type QuestionPage = { items: Question[]; next_cursor: string | null };
export type VoteResult = { score: number; vote: -1 | 0 | 1 };

export const TITLE_MIN = 10;
export const TITLE_MAX = 200;
export const BODY_MAX = 5000;
