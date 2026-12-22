import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Lightbulb, MessageSquare, Share } from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router";
import { Avatar } from "../../components/ui/Avatar";
import { FormError } from "../../components/ui/form";
import { Menu, type MenuItem } from "../../components/ui/Menu";
import { ConfirmDialog } from "../../components/ui/Modal";
import { api } from "../../lib/api";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { ReportDialog } from "../moderation/ReportDialog";
import { MAX_LENGTH, type Post } from "./types";

/** One post as a row, not a card (DESIGN_SYSTEM.md, Post). */
export function PostItem({ post, full = false }: { post: Post; full?: boolean }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const member = Boolean(session?.profile);
  const [insightful, setInsightful] = useState(post.viewer.insightful);
  const [count, setCount] = useState(post.insightful_count);
  const [saved, setSaved] = useState(post.viewer.bookmarked);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(post.body);
  const [current, setCurrent] = useState(post);
  const [dialog, setDialog] = useState<"delete" | "report" | null>(null);
  const [expanded, setExpanded] = useState(full);
  const [clamped, setClamped] = useState(false);
  const [notice, setNotice] = useState("");
  const body = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const el = body.current;
    if (el && !expanded) setClamped(el.scrollHeight > el.clientHeight + 1);
  }, [current.body_html, expanded]);

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["feed"] });
    void queryClient.invalidateQueries({ queryKey: ["profile-posts"] });
    void queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
  };
  const react = useMutation({
    mutationFn: (on: boolean) =>
      api<{ insightful: boolean; insightful_count: number }>(`/posts/${post.id}/reaction`, { method: on ? "PUT" : "DELETE" }),
    onMutate: (on) => {
      setInsightful(on);
      setCount((c) => c + (on ? 1 : -1));
    },
    onSuccess: (result) => {
      setInsightful(result.insightful);
      setCount(result.insightful_count);
    },
    onError: (_, on) => {
      setInsightful(!on);
      setCount((c) => c + (on ? -1 : 1));
    },
  });
  const save = useMutation({
    mutationFn: (on: boolean) => api(`/posts/${post.id}/bookmark`, { method: on ? "PUT" : "DELETE" }),
    onMutate: (on) => setSaved(on),
    onError: (_, on) => setSaved(!on),
    onSettled: () => void queryClient.invalidateQueries({ queryKey: ["bookmarks"] }),
  });
  const edit = useMutation({
    mutationFn: () => api<Post>(`/posts/${post.id}`, { method: "PATCH", body: { body: draft } }),
    onSuccess: (updated) => {
      setCurrent(updated);
      setEditing(false);
      refresh();
    },
  });
  const remove = useMutation({
    mutationFn: () => api(`/posts/${post.id}`, { method: "DELETE" }),
    onSuccess: () => {
      setDialog(null);
      refresh();
      if (full) navigate("/", { replace: true });
      else setCurrent({ ...current, status: "deleted" });
    },
  });

  if (current.status === "deleted") return null;
  const name = current.author.display_name ?? current.author.username;
  const link = `/p/${post.id}`;
  const removed = current.status === "removed";
  const items: MenuItem[] = !member
    ? []
    : current.viewer.own
      ? removed
        ? []
        : [
            { label: t("post.edit"), onSelect: () => setEditing(true) },
            { label: t("post.delete"), onSelect: () => setDialog("delete"), danger: true },
          ]
      : [{ label: t("post.report"), onSelect: () => setDialog("report") }];

  const share = async () => {
    const url = new URL(link, window.location.origin).toString();
    if (navigator.share) {
      await navigator.share({ url }).catch(() => undefined);
    } else {
      await navigator.clipboard?.writeText(url);
      setNotice(t("post.copied"));
    }
  };

  return (
    <article className="sc-post" data-cursor={full ? undefined : "label"} data-cursor-label={full ? undefined : t("post.open")}>
      <Link to={`/u/${current.author.username}`} tabIndex={-1} aria-hidden>
        <Avatar name={name} />
      </Link>
      <div className="sc-post-main">
        <div className="flex items-start justify-between gap-2">
          <div className="sc-post-head">
            <Link className="sc-name hover:underline" to={`/u/${current.author.username}`}>
              {name}
            </Link>
            <span>@{current.author.username}</span>
            <span aria-hidden>·</span>
            <Link to={link} className="hover:underline">
              <time className="sc-time" dateTime={current.created_at} title={new Date(current.created_at).toLocaleString(i18n.language)}>
                {shortTime(current.created_at, Date.now(), i18n.language)}
              </time>
            </Link>
            {current.edited_at && <span>· {t("post.edited")}</span>}
            {current.community && (
              <>
                <span aria-hidden>·</span>
                <Link className="sc-post-community hover:underline" to={`/c/${current.community.slug}`}>
                  {current.community.name}
                </Link>
              </>
            )}
          </div>
          <Menu label={t("post.more")} items={items} />
        </div>

        {removed ? (
          <p className="sc-post-body text-ink-muted">{t("post.removed")}</p>
        ) : editing ? (
          <form
            className="mt-2 flex flex-col gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              edit.mutate();
            }}
          >
            <FormError error={edit.error} />
            <textarea
              className="sc-input sc-textarea"
              aria-label={t("post.editLabel")}
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              rows={4}
              autoFocus
              data-cursor="text"
            />
            <div className="flex items-center justify-end gap-2">
              <span className={`sc-composer-count ${draft.length > MAX_LENGTH ? "text-danger" : ""}`}>
                {draft.length} / {MAX_LENGTH}
              </span>
              <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setEditing(false)}>
                {t("common.cancel")}
              </button>
              <button
                className="sc-btn sc-btn-primary sc-btn-sm"
                type="submit"
                disabled={!draft.trim() || draft.length > MAX_LENGTH || edit.isPending}
              >
                {t("post.save")}
              </button>
            </div>
          </form>
        ) : (
          <>
            <div
              ref={body}
              className={`sc-post-body sc-prose ${expanded ? "" : "line-clamp-8"}`}
              // Rendered and sanitised by the server (backend/app/core/markdown.py).
              dangerouslySetInnerHTML={{ __html: current.body_html }}
            />
            {clamped && !expanded && (
              <button className="text-body mt-1 underline" type="button" onClick={() => setExpanded(true)}>
                {t("post.showMore")}
              </button>
            )}
          </>
        )}

        {!removed && !editing && (
          <div className="sc-actions">
            <Link className="sc-action" to={link} aria-label={t("post.replies", { count: current.comment_count })}>
              <MessageSquare className="sc-icon" aria-hidden />
              {current.comment_count > 0 && current.comment_count}
            </Link>
            <button
              className="sc-action"
              type="button"
              aria-pressed={insightful}
              aria-label={t("post.insightful", { count })}
              disabled={!member || react.isPending}
              title={member ? undefined : t("post.joinToReact")}
              onClick={() => react.mutate(!insightful)}
            >
              <Lightbulb className="sc-icon" aria-hidden />
              {count > 0 && count}
            </button>
            {member && (
              <button
                className="sc-action"
                type="button"
                aria-pressed={saved}
                aria-label={saved ? t("post.unbookmark") : t("post.bookmark")}
                disabled={save.isPending}
                onClick={() => save.mutate(!saved)}
              >
                <Bookmark className="sc-icon" aria-hidden />
              </button>
            )}
            <button className="sc-action" type="button" aria-label={t("post.share")} onClick={() => void share()}>
              <Share className="sc-icon" aria-hidden />
            </button>
          </div>
        )}
        {notice && (
          <p className="text-meta text-ink-muted" role="status">
            {notice}
          </p>
        )}
        <FormError error={react.error ?? save.error} />
      </div>

      {dialog === "delete" && (
        <ConfirmDialog
          title={t("post.deleteTitle")}
          body={t("post.deleteBody")}
          confirm={t("post.delete")}
          cancel={t("common.cancel")}
          danger
          pending={remove.isPending}
          onConfirm={() => remove.mutate()}
          onClose={() => setDialog(null)}
        />
      )}
      {dialog === "report" && <ReportDialog target={{ target_type: "post", target_id: post.id }} onClose={() => setDialog(null)} />}
    </article>
  );
}
