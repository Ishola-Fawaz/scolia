export type Interest = { slug: string; name: string };

export type Profile = {
  username: string;
  display_name: string | null;
  bio: string | null;
  institution: string | null;
  interests: Interest[];
  joined_at: string;
};
