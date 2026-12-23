import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, setCsrfToken } from "../../lib/api";
import type { Profile } from "../profiles/types";

export type Session = {
  user: { id: string; email: string; email_verified: boolean; role: "member" | "moderator" | "admin" };
  profile: Profile | null;
  csrf_token: string;
  /** Signing in cancelled the account's deletion. */
  reopened?: boolean;
};

export const SESSION_KEY = ["session"];

/** The signed-in person, or null when signed out. */
export function useSession() {
  return useQuery({
    queryKey: SESSION_KEY,
    // A check that useSetSession cancelled can still come back. Its answer predates the
    // session stored since, so it mustn't touch the CSRF token (and the query ignores it).
    queryFn: async ({ signal }) => {
      try {
        const session = await api<Session>("/auth/session");
        if (!signal.aborted) setCsrfToken(session.csrf_token);
        return session;
      } catch (error) {
        if (!signal.aborted && error instanceof ApiError && error.status === 401) {
          setCsrfToken(null);
          return null;
        }
        throw error;
      }
    },
    staleTime: 5 * 60_000,
  });
}

/** Store a session returned by sign-in or email verification. */
export function useSetSession() {
  const client = useQueryClient();
  return (session: Session | null) => {
    // A check already on its way, such as the one sent as the page loaded, would answer from
    // before this: a late "signed out" would undo the sign-in. Drop it first.
    void client.cancelQueries({ queryKey: SESSION_KEY });
    setCsrfToken(session?.csrf_token ?? null);
    client.setQueryData(SESSION_KEY, session);
  };
}
