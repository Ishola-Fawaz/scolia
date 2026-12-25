import type { Community } from "../communities/types";
import type { Post } from "../posts/types";
import type { Question } from "../questions/types";
import type { Resource } from "../resources/types";

export type Person = { username: string; display_name: string | null; institution: string | null; bio: string | null };

export type SearchResults = {
  posts: Post[];
  questions: Question[];
  people: Person[];
  communities: Community[];
  resources?: Resource[];
  next_cursor: string | null;
};

export const KINDS = ["all", "posts", "questions", "resources", "people", "communities"] as const;
export type Kind = (typeof KINDS)[number];
export type Section = Exclude<Kind, "all">;
