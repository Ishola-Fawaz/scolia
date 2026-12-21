import { useTranslation } from "react-i18next";
import { Link } from "react-router";

export function NotFoundPage() {
  const { t } = useTranslation();
  return (
    <div className="px-4 py-6">
      <h1 className="text-title">{t("notFound.title")}</h1>
      <p className="text-body mt-3 mb-6 text-ink-muted">{t("notFound.body")}</p>
      <Link className="sc-btn sc-btn-primary" data-cursor="link" to="/">
        {t("notFound.home")}
      </Link>
    </div>
  );
}
