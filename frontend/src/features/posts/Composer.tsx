import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Avatar } from "../../components/ui/Avatar";
import { FormError } from "../../components/ui/form";
import { api } from "../../lib/api";
import type { Session } from "../auth/session";
import { MAX_LENGTH, type CommunityRef, type Post } from "./types";

const DRAFT_KEY = "scolia-draft";

/** Writes a post. The draft is kept in this browser until it's posted. */
export function Composer({
  session,
  onPosted,
  autoFocus = false,
  community,
}: {
  session: Session;
  onPosted?: (post: Post) => void;
  autoFocus?: boolean;
  community?: CommunityRef;
}) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const draftKey = community ? `${DRAFT_KEY}:${community.slug}` : DRAFT_KEY;
  const [body, setBody] = useState(() => localStorage.getItem(draftKey) ?? "");
  const profile = session.profile!;
  const over = body.length > MAX_LENGTH;

  useEffect(() => {
    if (body) localStorage.setItem(draftKey, body);
    else localStorage.removeItem(draftKey);
  }, [body, draftKey]);

  const create = useMutation({
    mutationFn: () => api<Post>("/posts", { method: "POST", body: { body, community: community?.slug ?? null } }),
    onSuccess: (post) => {
      setBody("");
      void queryClient.invalidateQueries({ queryKey: ["feed"] });
      if (community) void queryClient.invalidateQueries({ queryKey: ["community-posts", community.slug] });
      void queryClient.invalidateQueries({ queryKey: ["profile-posts", profile.username] });
      onPosted?.(post);
    },
  });

  return (
    <form
      className="sc-composer max-w-none"
      onSubmit={(event) => {
        event.preventDefault();
        create.mutate();
      }}
    >
      <Avatar name={profile.display_name ?? profile.username} />
      <div className="sc-composer-main">
        <FormError error={create.error} />
        <textarea
          aria-label={t("composer.label")}
          placeholder={community ? t("composer.placeholderIn", { name: community.name }) : t("composer.placeholder")}
          value={body}
          autoFocus={autoFocus}
          onChange={(event) => setBody(event.target.value)}
          data-cursor="text"
        />
        <div className="sc-composer-bar">
          <span className="text-meta text-ink-muted">{t("composer.markdown")}</span>
          <span className="sc-grow" />
          <span className={`sc-composer-count ${over ? "text-danger" : ""}`} aria-live="polite">
            {body.length} / {MAX_LENGTH}
          </span>
          <button className="sc-btn sc-btn-primary sc-btn-sm" type="submit" disabled={!body.trim() || over || create.isPending} data-cursor="link">
            {create.isPending ? t("composer.posting") : t("composer.post")}
          </button>
        </div>
      </div>
    </form>
  );
}
