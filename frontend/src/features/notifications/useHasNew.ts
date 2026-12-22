import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { useSession } from "../auth/session";

export const statusKey = (userId: string | undefined) => ["notifications", "status", userId];

/**
 * Whether there's anything new, for the dot on Notifications: a yes or no, never a count.
 * Checked about once a minute while the tab is visible, and again when someone returns to it.
 */
export function useHasNewNotifications(): boolean {
  const { data: session } = useSession();
  const member = Boolean(session?.profile);
  const status = useQuery({
    queryKey: statusKey(session?.user.id),
    queryFn: () => api<{ new: boolean }>("/notifications/status"),
    enabled: member,
    refetchInterval: 60_000,
  });
  return member && Boolean(status.data?.new);
}
