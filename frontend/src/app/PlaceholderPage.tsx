import { useTranslation } from "react-i18next";

type Page =
  | "home"
  | "search"
  | "communities"
  | "questions"
  | "library"
  | "notifications"
  | "profile"
  | "compose";

export function PlaceholderPage({ page }: { page: Page }) {
  const { t } = useTranslation();
  return (
    <div className="px-4 py-6">
      <h1 className="text-title">{t(`nav.${page}`)}</h1>
      <p className="text-body mt-3 text-ink-muted">{t(`placeholder.${page}`)}</p>
      <p className="text-body mt-1 text-ink-muted">{t("placeholder.status")}</p>
    </div>
  );
}
