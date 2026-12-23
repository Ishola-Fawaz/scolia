import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router";
import { useScrollToHash } from "../../components/layout/useScrollToHash";
import { Avatar } from "../../components/ui/Avatar";
import { FormError } from "../../components/ui/form";
import { Menu, type MenuItem } from "../../components/ui/Menu";
import { ConfirmDialog } from "../../components/ui/Modal";
import { api, ApiError } from "../../lib/api";
import { useArrive } from "../../lib/motion";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { RemoveDialog } from "../moderation/NoteDialog";
import { ReportDialog } from "../moderation/ReportDialog";
import { useAuthorName } from "./Author";
import { PostItem } from "./PostItem";
import { PostSkeleton } from "./PostList";
import { MAX_LENGTH, type Comment, type Post } from "./types";

export function PostPage() {
  const { t } = useTranslation();
  const { postId = "" } = useParams();
  const { data: session } = useSession();
  const nameOf = useAuthorName();
  const post = useQuery({
    queryKey: ["post", postId],
    queryFn: () => api<Post>(`/posts/${postId}`),
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 1,
  });
  const comments = useQuery({
    queryKey: ["comments", postId],
    queryFn: () => api<Comment[]>(`/posts/${postId}/comments`),
    enabled: post.isSuccess,
  });
  useScrollToHash(comments.isSuccess);

  if (post.isPending) return <PostSkeleton />;
  if (post.isError) {
    const missing = post.error instanceof ApiError && post.error.status === 404;
    return (
      <div className="flex flex-col items-start gap-3 px-4 py-6">
        {missing ? (
          <>
            <h1 className="text-title">{t("post.missingTitle")}</h1>
            <p className="text-body text-ink-muted">{t("post.missingBody")}</p>
          </>
        ) : (
          <FormError error={post.error} />
        )}
        <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/">
          {t("notFound.home")}
        </Link>
      </div>
    );
  }

  const canReply = Boolean(session?.profile) && post.data.status === "published";
  const children = new Map<string | null, Comment[]>();
  for (const c of comments.data ?? []) {
    children.set(c.parent_id, [...(children.get(c.parent_id) ?? []), c]);
  }
  return (
    <div>
      <h1 className="sr-only">{t("post.title", { name: nameOf(post.data.author) })}</h1>
      <PostItem key={post.data.id} post={post.data} full />
      {canReply && (
        <div className="border-b border-line p-4">
          <ReplyForm postId={postId} parentId={null} />
        </div>
      )}
      <section aria-label={t("comments.label")}>
        {comments.isPending && <PostSkeleton />}
        {comments.isError && (
          <div className="p-4">
            <FormError error={comments.error} />
          </div>
        )}
        {comments.isSuccess && !comments.data.length && (
          <p className="text-body px-4 py-6 text-ink-muted">{canReply ? t("comments.emptyCanReply") : t("comments.empty")}</p>
        )}
        <Thread parentId={null} childrenOf={children} canReply={canReply} postId={postId} community={post.data.community?.slug ?? null} />
      </section>
    </div>
  );
}

function Thread({
  parentId,
  childrenOf,
  canReply,
  postId,
  community,
}: {
  parentId: string | null;
  childrenOf: Map<string | null, Comment[]>;
  canReply: boolean;
  postId: string;
  community: string | null;
}) {
  const arrive = useArrive();
  const list = childrenOf.get(parentId) ?? [];
  // There even while empty, so replies that load, or are written, rise in; those already on
  // screen when it appears don't (initial={false}).
  return (
    <ul className={`relative ${parentId ? "ms-6 border-s-2 border-line" : ""}`} hidden={!list.length}>
      <AnimatePresence initial={false} mode="popLayout">
        {list.map((comment, index) => (
          <m.li key={comment.id} {...arrive(index)}>
            <CommentItem comment={comment} canReply={canReply && comment.depth < 2} postId={postId} community={community} />
            <Thread parentId={comment.id} childrenOf={childrenOf} canReply={canReply} postId={postId} community={community} />
          </m.li>
        ))}
      </AnimatePresence>
    </ul>
  );
}

function CommentItem({
  comment,
  canReply,
  postId,
  community,
}: {
  comment: Comment;
  canReply: boolean;
  postId: string;
  /** The post's community, whose moderators can remove the reply. */
  community: string | null;
}) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const [replying, setReplying] = useState(false);
  const [dialog, setDialog] = useState<"delete" | "report" | "moderate" | null>(null);
  const remove = useMutation({
    mutationFn: () => api(`/comments/${comment.id}`, { method: "DELETE" }),
    onSuccess: () => {
      setDialog(null);
      void queryClient.invalidateQueries({ queryKey: ["comments", postId] });
      void queryClient.invalidateQueries({ queryKey: ["post", postId] });
    },
  });

  if (comment.status !== "published" || !comment.author) {
    return <p className="text-body px-4 py-3 text-ink-muted">{t(`comments.status.${comment.status}`)}</p>;
  }
  const name = comment.author.display_name ?? comment.author.username;
  const items: MenuItem[] = !session?.profile
    ? []
    : comment.own
      ? [{ label: t("post.delete"), onSelect: () => setDialog("delete"), danger: true }]
      : [
          { label: t("post.report"), onSelect: () => setDialog("report") },
          ...(comment.moderate && community
            ? [{ label: t("moderation.remove.action"), onSelect: () => setDialog("moderate"), danger: true }]
            : []),
        ];

  return (
    <div id={`comment-${comment.id}`} tabIndex={-1} className="flex gap-3 px-4 py-3 outline-none">
      <Avatar name={name} size="sm" />
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-2">
          <div className="sc-post-head">
            <Link className="sc-name hover:underline" to={`/u/${comment.author.username}`}>
              {name}
            </Link>
            <span>@{comment.author.username}</span>
            <span aria-hidden>·</span>
            <time className="sc-time" dateTime={comment.created_at}>
              {shortTime(comment.created_at, Date.now(), i18n.language)}
            </time>
          </div>
          <Menu label={t("comments.more")} items={items} />
        </div>
        <div className="sc-post-body sc-prose" dangerouslySetInnerHTML={{ __html: comment.body_html }} />
        {canReply && !replying && (
          <button className="text-meta mt-1 text-ink-muted hover:text-ink" type="button" onClick={() => setReplying(true)}>
            {t("comments.reply")}
          </button>
        )}
        {replying && (
          <div className="mt-2">
            <ReplyForm postId={postId} parentId={comment.id} onDone={() => setReplying(false)} />
          </div>
        )}
        <FormError error={remove.error} />
      </div>
      <AnimatePresence>
        {dialog === "delete" && (
          <ConfirmDialog
            key="delete"
            title={t("comments.deleteTitle")}
            body={t("comments.deleteBody")}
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
        {dialog === "report" && (
          <ReportDialog key="report" target={{ target_type: "comment", target_id: comment.id }} onClose={() => setDialog(null)} />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {dialog === "moderate" && community && (
          <RemoveDialog
            key="moderate"
            community={community}
            target={{ target_type: "comment", target_id: comment.id }}
            onRemoved={() => {
              void queryClient.invalidateQueries({ queryKey: ["comments", postId] });
              void queryClient.invalidateQueries({ queryKey: ["post", postId] });
            }}
            onClose={() => setDialog(null)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

function ReplyForm({ postId, parentId, onDone }: { postId: string; parentId: string | null; onDone?: () => void }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [body, setBody] = useState("");
  const send = useMutation({
    mutationFn: () => api<Comment>(`/posts/${postId}/comments`, { method: "POST", body: { body, parent_id: parentId } }),
    onSuccess: () => {
      setBody("");
      onDone?.();
      void queryClient.invalidateQueries({ queryKey: ["comments", postId] });
      void queryClient.invalidateQueries({ queryKey: ["post", postId] });
      void queryClient.invalidateQueries({ queryKey: ["feed"] });
    },
  });
  return (
    <form
      className="flex flex-col gap-2"
      onSubmit={(event) => {
        event.preventDefault();
        send.mutate();
      }}
    >
      <FormError error={send.error} />
      <textarea
        className="sc-input sc-textarea"
        aria-label={t("comments.replyLabel")}
        placeholder={t("comments.placeholder")}
        rows={2}
        value={body}
        autoFocus={Boolean(parentId)}
        onChange={(event) => setBody(event.target.value)}
        data-cursor="text"
      />
      <div className="flex items-center justify-end gap-2">
        {body.length > MAX_LENGTH && <span className="sc-composer-count text-danger">{body.length} / {MAX_LENGTH}</span>}
        {onDone && (
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={onDone}>
            {t("common.cancel")}
          </button>
        )}
        <button
          className="sc-btn sc-btn-primary sc-btn-sm"
          type="submit"
          disabled={!body.trim() || body.length > MAX_LENGTH || send.isPending}
        >
          {t("comments.send")}
        </button>
      </div>
    </form>
  );
}
