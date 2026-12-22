import type { CommunityRef } from "../posts/types";

export type Community = CommunityRef & {
  description: string;
  member_count: number;
  created_at: string;
  viewer: { member: boolean; role: "member" | "moderator" | null };
};
