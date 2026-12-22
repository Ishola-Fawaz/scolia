import { useInfiniteQuery } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { FormError } from "../../components/ui/form";
import { api } from "../../lib/api";
import { shortTime } from "../../lib/time";
import { PostSkeleton } from "../posts/PostList";
import type { Question, QuestionPage } from "./types";

export function QuestionList({ queryKey, path, empty }: { queryKey: unknown[]; path: string; empty: string }) {
  const { t } = useTranslation();
  const list = useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam }) =>
      api<QuestionPage>(pageParam ? `${path}${path.includes("?") ? "&" : "?"}cursor=${encodeURIComponent(pageParam)}` : path),
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
  if (list.isPending) return <PostSkeleton />;
  if (list.isError) {
    return (
      <div className="flex flex-col items-start gap-3 p-4">
        <FormError error={list.error} />
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => void list.refetch()}>
          {t("common.retry")}
        </button>
      </div>
    );
  }
  const items = list.data.pages.flatMap((page) => page.items);
  if (!items.length) return <p className="text-body px-4 py-8 text-ink-muted">{empty}</p>;
  return (
    <div>
      <ul>
        {items.map((q) => (
          <QuestionRow key={q.id} question={q} />
        ))}
      </ul>
      {list.hasNextPage && (
        <div className="flex justify-center p-4">
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled={list.isFetchingNextPage} onClick={() => void list.fetchNextPage()}>
            {list.isFetchingNextPage ? t("common.loading") : t("questions.more")}
          </button>
        </div>
      )}
    </div>
  );
}

export function QuestionRow({ question: q }: { question: Question }) {
  const { t, i18n } = useTranslation();
  const name = q.author.display_name ?? q.author.username;
  return (
    <li className="flex gap-4 border-b border-line px-4 py-4">
      <div className="text-meta flex w-24 shrink-0 flex-col items-end gap-1 font-mono whitespace-nowrap text-ink-muted">
        <span>{t("questions.votes", { count: q.score })}</span>
        {q.accepted_answer_id ? (
          <span className="sc-accepted" title={t("questions.hasAccepted")}>
            <Check className="sc-icon" aria-hidden />
            {t("questions.answers", { count: q.answer_count })}
          </span>
        ) : (
          <span>{t("questions.answers", { count: q.answer_count })}</span>
        )}
      </div>
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <Link className="sc-post-title mt-0 hover:underline" to={`/q/${q.id}`}>
          {q.title}
        </Link>
        <p className="text-meta text-ink-muted">
          {q.community && (
            <>
              <Link className="sc-post-community hover:underline" to={`/c/${q.community.slug}`}>
                {q.community.name}
              </Link>{" "}
              ·{" "}
            </>
          )}
          <Link className="hover:underline" to={`/u/${q.author.username}`}>
            {name}
          </Link>{" "}
          · <time dateTime={q.created_at}>{shortTime(q.created_at, Date.now(), i18n.language)}</time>
        </p>
      </div>
    </li>
  );
}
