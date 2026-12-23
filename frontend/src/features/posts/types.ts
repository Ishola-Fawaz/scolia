export type Author = {
  username: string;
  display_name: string | null;
  /** An erased account's: shown as "Deleted account", with no link to a profile. */
  deleted?: boolean;
};

export type CommunityRef = { slug: string; name: string; symbol: string };

export type Post = {
  id: string;
  author: Author;
  community: CommunityRef | null;
  status: "published" | "removed" | "deleted";
  body: string;
  body_html: string;
  created_at: string;
  edited_at: string | null;
  comment_count: number;
  insightful_count: number;
  /** moderate: the viewer moderates the post's community, so can remove it. */
  viewer: { insightful: boolean; bookmarked: boolean; own: boolean; moderate?: boolean };
};

export type PostPage = { items: Post[]; next_cursor: string | null };

export type Comment = {
  id: string;
  post_id: string;
  parent_id: string | null;
  depth: number;
  author: Author | null;
  status: "published" | "removed" | "deleted" | "hidden";
  body: string;
  body_html: string;
  created_at: string;
  edited_at: string | null;
  own: boolean;
  moderate?: boolean;
};

export const MAX_LENGTH = 2000;
