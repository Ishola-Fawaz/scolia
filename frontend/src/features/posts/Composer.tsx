import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Avatar } from "../../components/ui/Avatar";
import { FormError } from "../../components/ui/form";
import { api } from "../../lib/api";
import type { Session } from "../auth/session";
import { MAX_LENGTH, type Post } from "./types";

const DRAFT_KEY = "scolia-draft";

/** Writes a post. The draft is kept in this browser until it's posted. */
export function Composer({ session, onPosted, autoFocus = false }: { session: Session; onPosted?: (post: Post) => void; autoFocus?: boolean }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [body, setBody] = useState(() => localStorage.getItem(DRAFT_KEY) ?? "");
  const profile = session.profile!;
  const over = body.length > MAX_LENGTH;

  useEffect(() => {
    if (body) localStorage.setItem(DRAFT_KEY, body);
    else localStorage.removeItem(DRAFT_KEY);
  }, [body]);

  const create = useMutation({
    mutationFn: () => api<Post>("/posts", { method: "POST", body: { body } }),
    onSuccess: (post) => {
      setBody("");
      void queryClient.invalidateQueries({ queryKey: ["feed"] });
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
          placeholder={t("composer.placeholder")}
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
