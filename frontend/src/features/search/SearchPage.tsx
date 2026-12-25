import { useInfiniteQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { Avatar } from "../../components/ui/Avatar";
import { FormError } from "../../components/ui/form";
import { Tabs } from "../../components/ui/Tabs";
import { api } from "../../lib/api";
import { useArrive, useArriving } from "../../lib/motion";
import { CommunityRow } from "../communities/CommunityRow";
import { PostItem } from "../posts/PostItem";
import { PostSkeleton } from "../posts/PostList";
import { QuestionRow } from "../questions/QuestionList";
import { ResourceRow } from "../resources/ResourceCard";
import { KINDS, type Kind, type Person, type SearchResults, type Section } from "./types";

const SECTIONS: Section[] = ["questions", "posts", "resources", "people", "communities"];
type Merged = Required<Pick<SearchResults, Section>>;
const DEBOUNCE_MS = 300;

export function SearchPage() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const requested = params.get("type") as Kind | null;
  const kind: Kind = requested && KINDS.includes(requested) ? requested : "all";
  const [draft, setDraft] = useState(q);

  // Update the address (and so the results) once typing pauses.
  useEffect(() => {
    const term = draft.trim();
    if (term === q) return;
    const timer = setTimeout(() => {
      setParams((current) => {
        const next = new URLSearchParams(current);
        if (term) next.set("q", term);
        else next.delete("q");
        return next;
      }, { replace: true });
    }, DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [draft, q, setParams]);

  const choose = (next: Kind) =>
    setParams((current) => {
      const updated = new URLSearchParams(current);
      if (next === "all") updated.delete("type");
      else updated.set("type", next);
      return updated;
    }, { replace: true });

  return (
    <div>
      <div className="flex flex-col gap-4 border-b border-line px-4 py-6">
        <PageTitle>{t("search.title")}</PageTitle>
        <form role="search" onSubmit={(event) => event.preventDefault()}>
          <label className="sc-search w-full">
            <Search className="sc-icon" aria-hidden />
            <input
              type="search"
              aria-label={t("search.label")}
              placeholder={t("search.placeholder")}
              value={draft}
              maxLength={100}
              autoFocus
              onChange={(event) => setDraft(event.target.value)}
              data-cursor="text"
            />
          </label>
        </form>
        {q && <Tabs tabs={KINDS} value={kind} label={t("search.kinds")} render={(name) => t(`search.tabs.${name}`)} onChange={choose} />}
      </div>
      {q ? (
        <div role="tabpanel">
          <Results key={`${kind}:${q}`} q={q} kind={kind} onSeeAll={choose} />
        </div>
      ) : (
        <p className="text-body px-4 py-8 text-ink-muted">{t("search.hint")}</p>
      )}
    </div>
  );
}

function Results({ q, kind, onSeeAll }: { q: string; kind: Kind; onSeeAll: (kind: Kind) => void }) {
  const { t } = useTranslation();
  const path = `/search?${new URLSearchParams({ q, type: kind })}`;
  const results = useInfiniteQuery({
    queryKey: ["search", kind, q],
    queryFn: ({ pageParam }) => api<SearchResults>(pageParam ? `${path}&cursor=${encodeURIComponent(pageParam)}` : path),
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
  const arriving = useArriving(results.dataUpdatedAt);

  if (results.isPending) return <PostSkeleton />;
  if (results.isError) {
    return (
      <div className="flex flex-col items-start gap-3 p-4">
        <FormError error={results.error} />
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => void results.refetch()}>
          {t("common.retry")}
        </button>
      </div>
    );
  }
  const pages = results.data.pages;
  const merged: Merged = {
    posts: pages.flatMap((page) => page.posts),
    questions: pages.flatMap((page) => page.questions),
    people: pages.flatMap((page) => page.people),
    communities: pages.flatMap((page) => page.communities),
    resources: pages.flatMap((page) => page.resources ?? []),
  };
  const shown = kind === "all" ? SECTIONS : [kind];
  const total = shown.reduce((sum, name) => sum + merged[name].length, 0);
  if (!total) {
    return (
      <p className="text-body px-4 py-8 text-ink-muted" role="status">
        {t("search.empty", { q })}
      </p>
    );
  }
  return (
    <div>
      <p className="sr-only" role="status">
        {t("search.count", { count: total })}
      </p>
      {shown.map((name) =>
        merged[name].length ? (
          <section key={name} aria-labelledby={`results-${name}`}>
            <div className="flex items-center justify-between border-b border-line px-4 py-3">
              <h2 id={`results-${name}`} className="text-body-strong">
                {t(`search.tabs.${name}`)}
              </h2>
              {kind === "all" && merged[name].length >= 5 && (
                <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => onSeeAll(name)}>
                  {t("search.seeAll", { section: t(`search.tabs.${name}`) })}
                </button>
              )}
            </div>
            <SectionItems name={name} items={merged} arriving={arriving} />
          </section>
        ) : null,
      )}
      {results.hasNextPage && (
        <div className="flex justify-center p-4">
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled={results.isFetchingNextPage} onClick={() => void results.fetchNextPage()}>
            {results.isFetchingNextPage ? t("common.loading") : t("feed.more")}
          </button>
        </div>
      )}
    </div>
  );
}

/** One section's results, which rise in as they arrive (lib/motion.ts, arrive). */
function SectionItems({ name, items, arriving }: { name: Section; items: Merged; arriving: boolean }) {
  const arrive = useArrive();
  const presence = (children: ReactNode) => (
    <AnimatePresence initial={arriving} mode="popLayout">
      {children}
    </AnimatePresence>
  );
  if (name === "posts") {
    return (
      <div className="sc-feed max-w-none">
        {presence(
          items.posts.map((p, index) => (
            <m.div key={p.id} {...arrive(index)}>
              <PostItem post={p} />
            </m.div>
          )),
        )}
      </div>
    );
  }
  if (name === "questions") {
    return <ul className="relative">{presence(items.questions.map((q, index) => <QuestionRow key={q.id} question={q} index={index} />))}</ul>;
  }
  if (name === "resources") {
    return <ul className="relative">{presence(items.resources.map((r, index) => <ResourceRow key={r.id} resource={r} index={index} />))}</ul>;
  }
  if (name === "people") {
    return <ul className="relative">{presence(items.people.map((p, index) => <PersonRow key={p.username} person={p} index={index} />))}</ul>;
  }
  return (
    <ul className="relative">
      {presence(items.communities.map((c, index) => <CommunityRow key={c.slug} community={c} className="px-4" index={index} />))}
    </ul>
  );
}

function PersonRow({ person: p, index }: { person: Person; index: number }) {
  const arrive = useArrive();
  const name = p.display_name ?? p.username;
  return (
    <m.li className="flex items-center gap-3 border-b border-line px-4 py-3" {...arrive(index)}>
      <Avatar name={name} />
      <div className="min-w-0 flex-1">
        <Link className="sc-name hover:underline" to={`/u/${p.username}`}>
          {name}
        </Link>
        <p className="text-meta truncate text-ink-muted">
          @{p.username}
          {p.institution && ` · ${p.institution}`}
        </p>
      </div>
    </m.li>
  );
}
