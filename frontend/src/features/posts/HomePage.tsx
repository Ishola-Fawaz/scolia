import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { Tabs } from "../../components/ui/Tabs";
import { useSession } from "../auth/session";
import { Composer } from "./Composer";
import { PostList } from "./PostList";

const TABS = ["for_you", "following", "latest"] as const;
type Tab = (typeof TABS)[number];

export function HomePage() {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const [params, setParams] = useSearchParams();
  const requested = params.get("tab") as Tab | null;
  const tabs = session?.profile ? TABS : (["for_you", "latest"] as const);
  const tab: Tab = requested && (tabs as readonly Tab[]).includes(requested) ? requested : "for_you";

  return (
    <div>
      <h1 className="sr-only">{t("nav.home")}</h1>
      {session?.profile ? (
        <div className="border-b border-line p-4">
          <Composer session={session} />
        </div>
      ) : (
        session === null && (
          <div className="flex flex-col items-start gap-3 border-b border-line p-4">
            <p className="text-body text-ink-muted">{t("feed.welcome")}</p>
            <Link className="sc-btn sc-btn-primary sc-btn-sm" to="/join">
              {t("auth.join.link")}
            </Link>
          </div>
        )
      )}
      <div className="flex justify-center border-b border-line px-4 py-3">
        <Tabs<Tab>
          tabs={tabs}
          value={tab}
          label={t("feed.label")}
          render={(name) => t(`feed.tabs.${name}`)}
          onChange={(name) => setParams(name === "for_you" ? {} : { tab: name }, { replace: true })}
        />
      </div>
      <div role="tabpanel">
        <PostList key={tab} queryKey={["feed", tab]} path={`/feed?tab=${tab}`} empty={t(`feed.empty.${tab}`)} />
      </div>
    </div>
  );
}
