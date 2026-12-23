import { useTranslation } from "react-i18next";
import { Navigate } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { useSession } from "../auth/session";
import { PostList } from "./PostList";

export function BookmarksPage() {
  const { t } = useTranslation();
  const { data: session, isPending } = useSession();
  if (isPending) return null;
  if (!session) return <Navigate to="/sign-in" replace />;
  return (
    <div>
      <div className="border-b border-line px-4 py-4">
        <PageTitle>{t("nav.bookmarks")}</PageTitle>
        <p className="text-meta mt-1 text-ink-muted">{t("bookmarks.private")}</p>
      </div>
      <PostList queryKey={["bookmarks"]} path="/bookmarks" empty={t("bookmarks.empty")} />
    </div>
  );
}
