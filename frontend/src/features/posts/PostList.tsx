import { useInfiniteQuery } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useTranslation } from "react-i18next";
import { FormError } from "../../components/ui/form";
import { api } from "../../lib/api";
import { useArrive, useArriving } from "../../lib/motion";
import { PostItem } from "./PostItem";
import type { PostPage } from "./types";

/** Any list of posts from the API, with "Show more" and every loading state. */
export function PostList({ queryKey, path, empty }: { queryKey: unknown[]; path: string; empty: string }) {
  const { t } = useTranslation();
  const posts = useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam }) =>
      api<PostPage>(pageParam ? `${path}${path.includes("?") ? "&" : "?"}cursor=${encodeURIComponent(pageParam)}` : path),
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
  const arriving = useArriving(posts.dataUpdatedAt);
  const arrive = useArrive();

  if (posts.isPending) return <PostSkeleton />;
  if (posts.isError) {
    return (
      <div className="flex flex-col items-start gap-3 p-4">
        <FormError error={posts.error} />
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => void posts.refetch()}>
          {t("common.retry")}
        </button>
      </div>
    );
  }
  const items = posts.data.pages.flatMap((page) => page.items.map((post, index) => ({ post, index })));
  if (!items.length) return <p className="text-body px-4 py-8 text-ink-muted">{empty}</p>;
  return (
    <div className="sc-feed max-w-none">
      <AnimatePresence initial={arriving} mode="popLayout">
        {items.map(({ post, index }) => (
          <m.div key={post.id} {...arrive(index)}>
            <PostItem post={post} />
          </m.div>
        ))}
      </AnimatePresence>
      {posts.hasNextPage && (
        <div className="flex justify-center p-4">
          <button
            className="sc-btn sc-btn-quiet sc-btn-sm"
            type="button"
            disabled={posts.isFetchingNextPage}
            onClick={() => void posts.fetchNextPage()}
          >
            {posts.isFetchingNextPage ? t("common.loading") : t("feed.more")}
          </button>
        </div>
      )}
    </div>
  );
}

export function PostSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading">
      {[0, 1, 2].map((i) => (
        <div key={i} className="sc-post">
          <div className="sc-skel h-10 w-10 shrink-0" />
          <div className="flex flex-1 flex-col gap-2">
            <div className="sc-skel w-1/3" />
            <div className="sc-skel w-full" />
            <div className="sc-skel w-2/3" />
          </div>
        </div>
      ))}
    </div>
  );
}
