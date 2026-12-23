import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Lightbulb, MessageSquare, Share } from "lucide-react";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { addTransitionType, startTransition, useLayoutEffect, useRef, useState, ViewTransition, type MouseEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router";
import { Avatar } from "../../components/ui/Avatar";
import { Burst } from "../../components/ui/Burst";
import { FormError } from "../../components/ui/form";
import { Menu, type MenuItem } from "../../components/ui/Menu";
import { ConfirmDialog } from "../../components/ui/Modal";
import { RollingNumber } from "../../components/ui/RollingNumber";
import { api } from "../../lib/api";
import { spring, useMotionReady } from "../../lib/motion";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { RemoveDialog } from "../moderation/NoteDialog";
import { ReportDialog } from "../moderation/ReportDialog";
import { AuthorName, useAuthorName } from "./Author";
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
  // How many times you've turned Insightful or the bookmark on here: each one plays the pop.
  const [lit, setLit] = useState(0);
  const [kept, setKept] = useState(0);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(post.body);
  const [current, setCurrent] = useState(post);
  const [dialog, setDialog] = useState<"delete" | "report" | "moderate" | null>(null);
  const [expanded, setExpanded] = useState(full);
  const [clamped, setClamped] = useState(false);
  const [notice, setNotice] = useState("");
  // A post deleted from a list folds away, then is gone (at once without Motion's code).
  const [leaving, setLeaving] = useState<"folding" | "gone" | null>(null);
  const [shown, setShown] = useState(post);
  const ready = useMotionReady();
  const nameOf = useAuthorName();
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
      else setLeaving(ready ? "folding" : "gone");
    },
  });

  // A newer copy from the server (the post page's refresh, a list fetched again) replaces what's
  // shown, except while an action on the post is under way: that copy may be from before it.
  if (post !== shown) {
    setShown(post);
    if (!editing && !react.isPending && !save.isPending && !edit.isPending) {
      setCurrent(post);
      setInsightful(post.viewer.insightful);
      setCount(post.insightful_count);
      setSaved(post.viewer.bookmarked);
    }
  }

  if (current.status === "deleted" || leaving === "gone") return null;
  const name = nameOf(current.author);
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
      : [
          { label: t("post.report"), onSelect: () => setDialog("report") },
          // A community's moderators can remove what's posted in it.
          ...(current.viewer.moderate && !removed && current.community
            ? [{ label: t("moderation.remove.action"), onSelect: () => setDialog("moderate"), danger: true }]
            : []),
        ];

  const share = async () => {
    const url = new URL(link, window.location.origin).toString();
    if (navigator.share) {
      await navigator.share({ url }).catch(() => undefined);
    } else {
      await navigator.clipboard?.writeText(url);
      setNotice(t("post.copied"));
    }
  };
  // Opening the post from a list is a navigation of type "open-post", so its row grows into
  // the post page (the ViewTransition below). The page starts from the post as this row shows
  // it, so the post is there to grow into straight away, and fetches it again as it opens.
  // Clicks for a new tab or window are left alone.
  const open = (event: MouseEvent<HTMLAnchorElement>) => {
    if (full || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    queryClient.setQueryData<Post>(["post", post.id], {
      ...current,
      insightful_count: count,
      viewer: { ...current.viewer, insightful, bookmarked: saved },
    });
    void queryClient.invalidateQueries({ queryKey: ["post", post.id], refetchType: "none" });
    startTransition(() => {
      addTransitionType("open-post");
      return navigate(link);
    });
  };

  const article = (
    <article className="sc-post" data-cursor={full ? undefined : "label"} data-cursor-label={full ? undefined : t("post.open")}>
      {current.author.deleted ? (
        <Avatar name={name} />
      ) : (
        <Link to={`/u/${current.author.username}`} tabIndex={-1} aria-hidden>
          <Avatar name={name} />
        </Link>
      )}
      <div className="sc-post-main">
        <div className="flex items-start justify-between gap-2">
          <div className="sc-post-head">
            <AuthorName className="sc-name" author={current.author} />
            {!current.author.deleted && <span>@{current.author.username}</span>}
            <span aria-hidden>·</span>
            <Link to={link} className="hover:underline" onClick={open}>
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
            <Link className="sc-action" to={link} onClick={open} aria-label={t("post.replies", { count: current.comment_count })}>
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
              onClick={() => {
                if (!insightful) setLit((n) => n + 1);
                react.mutate(!insightful);
              }}
            >
              <span className="sc-moment">
                <Lightbulb key={lit} className={`sc-icon ${lit ? "sc-pop" : ""}`} aria-hidden />
                <Burst play={lit} />
              </span>
              {count > 0 && <RollingNumber value={count} />}
            </button>
            {member && (
              <button
                className="sc-action"
                type="button"
                aria-pressed={saved}
                aria-label={saved ? t("post.unbookmark") : t("post.bookmark")}
                disabled={save.isPending}
                onClick={() => {
                  if (!saved) setKept((n) => n + 1);
                  save.mutate(!saved);
                }}
              >
                <span className="sc-moment">
                  <Bookmark key={kept} className={`sc-icon ${kept ? "sc-pop" : ""}`} aria-hidden />
                  <Burst play={kept} />
                </span>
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

      <AnimatePresence>
        {dialog === "delete" && (
          <ConfirmDialog
            key="delete"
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
      </AnimatePresence>
      <AnimatePresence>
        {dialog === "report" && <ReportDialog key="report" target={{ target_type: "post", target_id: post.id }} onClose={() => setDialog(null)} />}
      </AnimatePresence>
      <AnimatePresence>
        {dialog === "moderate" && current.community && (
          <RemoveDialog
            key="moderate"
            community={current.community.slug}
            target={{ target_type: "post", target_id: post.id }}
            onRemoved={() => {
              setCurrent({ ...current, status: "removed", body: "", body_html: "" });
              refresh();
              void queryClient.invalidateQueries({ queryKey: ["community-posts"] });
              void queryClient.invalidateQueries({ queryKey: ["post", post.id] });
            }}
            onClose={() => setDialog(null)}
          />
        )}
      </AnimatePresence>
    </article>
  );
  if (leaving === "folding") {
    return (
      <m.div
        initial={{ height: "auto", opacity: 1 }}
        animate={{ height: 0, opacity: 0 }}
        transition={spring.smooth}
        style={{ overflow: "hidden" }}
        onAnimationComplete={() => setLeaving("gone")}
      >
        {article}
      </m.div>
    );
  }
  // Named after the post, so opening it from a list grows the row into the post page. The
  // morph is only for "open-post" navigations: a row that leaves one list as the same post
  // appears in another (switching feed tabs, say) mustn't fly across the screen.
  return (
    <ViewTransition name={`post-${post.id}`} default="none" share={{ "open-post": "sc-morph", default: "none" }}>
      {article}
    </ViewTransition>
  );
}
