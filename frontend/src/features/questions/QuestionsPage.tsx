import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { Tabs } from "../../components/ui/Tabs";
import { useSession } from "../auth/session";
import { QuestionList } from "./QuestionList";

const TABS = ["newest", "unanswered", "top"] as const;
type Tab = (typeof TABS)[number];

export function QuestionsPage() {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const [params, setParams] = useSearchParams();
  const requested = params.get("tab") as Tab | null;
  const tab: Tab = requested && TABS.includes(requested) ? requested : "newest";
  return (
    <div>
      <div className="flex flex-col gap-4 border-b border-line px-4 py-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <PageTitle>{t("questions.title")}</PageTitle>
            <p className="text-body text-ink-muted">{t("questions.intro")}</p>
          </div>
          <Link className="sc-btn sc-btn-primary sc-btn-sm" to={session?.profile ? "/questions/ask" : "/sign-in"}>
            {t("questions.ask")}
          </Link>
        </div>
        <Tabs
          tabs={TABS}
          value={tab}
          label={t("questions.label")}
          render={(name) => t(`questions.tabs.${name}`)}
          onChange={(name) => setParams(name === "newest" ? {} : { tab: name }, { replace: true })}
        />
      </div>
      <div role="tabpanel">
        <QuestionList key={tab} queryKey={["questions", tab]} path={`/questions?tab=${tab}`} empty={t(`questions.empty.${tab}`)} />
      </div>
    </div>
  );
}
