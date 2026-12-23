import { PageTitle } from "../components/layout/PageTitle";
import { useTranslation } from "react-i18next";

type Page = "library";

export function PlaceholderPage({ page }: { page: Page }) {
  const { t } = useTranslation();
  return (
    <div className="px-4 py-6">
      <PageTitle>{t(`nav.${page}`)}</PageTitle>
      <p className="text-body mt-3 text-ink-muted">{t(`placeholder.${page}`)}</p>
      <p className="text-body mt-1 text-ink-muted">{t("placeholder.status")}</p>
    </div>
  );
}
