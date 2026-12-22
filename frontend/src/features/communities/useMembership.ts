import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Community } from "./types";

/** Join or leave, then refresh every cached view of that community. */
export function useMembership(slug: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (join: boolean) =>
      api<Community>(`/communities/${slug}/membership`, { method: join ? "PUT" : "DELETE" }),
    onSuccess: (community) => {
      queryClient.setQueryData(["community", slug], community);
      void queryClient.invalidateQueries({ queryKey: ["communities"] });
    },
  });
}
