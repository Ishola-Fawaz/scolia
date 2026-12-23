import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link, useParams, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError, Notice } from "../../components/ui/form";
import { Tabs } from "../../components/ui/Tabs";
import { api, ApiError } from "../../lib/api";
import { useSession } from "../auth/session";
import { Composer } from "../posts/Composer";
import { PostList, PostSkeleton } from "../posts/PostList";
import { QuestionList } from "../questions/QuestionList";
import { CommunityAbout } from "./CommunityAbout";
import { JoinButton } from "./JoinButton";
import type { Community } from "./types";

const TABS = ["posts", "questions", "about"] as const;

export function CommunityPage() {
  const { t } = useTranslation();
  const { slug = "" } = useParams();
  const { data: session } = useSession();
  const [params, setParams] = useSearchParams();
  const tab = TABS.find((name) => name === params.get("tab")) ?? "posts";
  const community = useQuery({
    queryKey: ["community", slug],
    queryFn: () => api<Community>(`/communities/${slug}`),
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 1,
  });

  if (community.isPending) return <PostSkeleton />;
  if (community.isError) {
    const missing = community.error instanceof ApiError && community.error.status === 404;
    return (
      <div className="flex flex-col items-start gap-3 px-4 py-6">
        {missing ? (
          <>
            <h1 className="text-title">{t("communities.missingTitle")}</h1>
            <p className="text-body text-ink-muted">{t("communities.missingBody")}</p>
          </>
        ) : (
          <FormError error={community.error} />
        )}
        <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/communities">
          {t("communities.title")}
        </Link>
      </div>
    );
  }
  const c = community.data;
  const member = Boolean(session?.profile) && c.viewer.member;
  return (
    <div>
      <header className="flex flex-col gap-3 border-b border-line px-4 py-6">
        <div className="flex items-center gap-3">
          <span className="sc-avatar sc-avatar-lg sc-avatar-community" aria-hidden>
            {c.symbol}
          </span>
          <div className="min-w-0 flex-1">
            <PageTitle>{c.name}</PageTitle>
            <p className="text-meta text-ink-muted">
              {t("communities.members", { count: c.member_count })}
              {c.viewer.role === "moderator" && ` · ${t("communities.moderator")}`}
            </p>
          </div>
          <JoinButton community={c} />
        </div>
        {c.description && <p className="text-body">{c.description}</p>}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Tabs
            tabs={TABS}
            value={tab}
            label={t("communities.tabsLabel")}
            render={(name) => t(`communities.${name}`)}
            onChange={(name) => setParams(name === "posts" ? {} : { tab: name }, { replace: true })}
          />
          {member && tab === "questions" && (
            <Link className="sc-btn sc-btn-primary sc-btn-sm" to={`/questions/ask?community=${c.slug}`}>
              {t("communities.ask")}
            </Link>
          )}
        </div>
      </header>
      {session?.profile && !member && tab !== "about" && (
        <div className="px-4 pt-4">
          <Notice>{t("communities.joinToPost")}</Notice>
        </div>
      )}
      <div role="tabpanel">
        {tab === "posts" ? (
          <>
            {member && session && (
              <div className="border-b border-line p-4">
                <Composer session={session} community={c} />
              </div>
            )}
            <PostList queryKey={["community-posts", c.slug]} path={`/communities/${c.slug}/posts`} empty={t("communities.noPosts")} />
          </>
        ) : tab === "questions" ? (
          <QuestionList queryKey={["questions", "community", c.slug]} path={`/questions?community=${c.slug}`} empty={t("questions.empty.newest")} />
        ) : (
          <CommunityAbout community={c} />
        )}
      </div>
    </div>
  );
}
