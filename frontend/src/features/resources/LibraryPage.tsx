import { useInfiniteQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { AnimatePresence } from "motion/react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError } from "../../components/ui/form";
import { Tabs } from "../../components/ui/Tabs";
import { api } from "../../lib/api";
import { useArriving } from "../../lib/motion";
import { useSession } from "../auth/session";
import { PostSkeleton } from "../posts/PostList";
import { ResourceRow } from "./ResourceCard";
import { CATEGORIES, type Category, type ResourcePage } from "./types";

const TABS = ["all", "mine"] as const;
type Tab = (typeof TABS)[number];

/** Files people share: browse by kind or community, or see your own uploads. */
export function LibraryPage() {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const [params, setParams] = useSearchParams();
  const username = session?.profile?.username;
  const tab: Tab = params.get("tab") === "mine" && username ? "mine" : "all";
  const category = CATEGORIES.find((c) => c === params.get("category")) ?? null;
  const community = params.get("community");

  const change = (next: { tab?: Tab; category?: Category | null; community?: string | null }) => {
    const merged = { tab, category, community, ...next };
    const query: Record<string, string> = {};
    if (merged.tab === "mine") query.tab = "mine";
    if (merged.category) query.category = merged.category;
    if (merged.community) query.community = merged.community;
    setParams(query, { replace: true });
  };

  const query = new URLSearchParams();
  if (tab === "mine" && username) query.set("author", username);
  if (category) query.set("category", category);
  if (community) query.set("community", community);
  const search = query.toString();
  const path = `/resources${search ? `?${search}` : ""}`;

  return (
    <div>
      <div className="flex flex-col gap-4 border-b border-line px-4 py-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <PageTitle>{t("library.title")}</PageTitle>
            <p className="text-body text-ink-muted">{t("library.intro")}</p>
          </div>
          {/* The upload page sends visitors to sign in. */}
          <Link className="sc-btn sc-btn-primary sc-btn-sm" to="/library/upload">
            {t("library.upload")}
          </Link>
        </div>
        {username && (
          <Tabs tabs={TABS} value={tab} label={t("library.tabsLabel")} render={(name) => t(`library.tabs.${name}`)} onChange={(name) => change({ tab: name })} />
        )}
        <div className="flex flex-wrap gap-2" role="group" aria-label={t("library.kinds")}>
          <button className="sc-chip" type="button" aria-pressed={!category} onClick={() => change({ category: null })}>
            {t("library.allKinds")}
          </button>
          {CATEGORIES.map((c) => (
            <button key={c} className="sc-chip" type="button" aria-pressed={category === c} onClick={() => change({ category: c })}>
              {t(`resource.categories.${c}`)}
            </button>
          ))}
          {community && (
            <button className="sc-chip sc-chip-outline" type="button" onClick={() => change({ community: null })} aria-label={t("library.clearCommunity", { community })}>
              {t("library.inCommunity", { community })}
              <X className="sc-icon" aria-hidden />
            </button>
          )}
        </div>
      </div>
      <div role={username ? "tabpanel" : undefined}>
        <ResourceList key={path} path={path} empty={tab === "mine" ? t("library.empty.mine") : t("library.empty.all")} />
      </div>
    </div>
  );
}

export function ResourceList({ path, empty }: { path: string; empty: string }) {
  const { t } = useTranslation();
  const list = useInfiniteQuery({
    queryKey: ["resources", path],
    queryFn: ({ pageParam }) => api<ResourcePage>(pageParam ? `${path}${path.includes("?") ? "&" : "?"}cursor=${encodeURIComponent(pageParam)}` : path),
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
  const arriving = useArriving(list.dataUpdatedAt);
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
      <ul className="relative">
        <AnimatePresence initial={arriving} mode="popLayout">
          {items.map((resource, index) => (
            <ResourceRow key={resource.id} resource={resource} index={index} />
          ))}
        </AnimatePresence>
      </ul>
      {list.hasNextPage && (
        <div className="flex justify-center p-4">
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled={list.isFetchingNextPage} onClick={() => void list.fetchNextPage()}>
            {list.isFetchingNextPage ? t("common.loading") : t("library.more")}
          </button>
        </div>
      )}
    </div>
  );
}
