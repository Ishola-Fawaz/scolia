export type Interest = { slug: string; name: string };

export type Profile = {
  username: string;
  display_name: string | null;
  bio: string | null;
  institution: string | null;
  interests: Interest[];
  joined_at: string;
};

export type ProfileDetail = Profile & {
  follower_count: number;
  following_count: number;
  reputation: number;
  viewer: { following: boolean; blocked: boolean } | null;
};
