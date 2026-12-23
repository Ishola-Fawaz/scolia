import { useTranslation } from "react-i18next";
import { Navigate, useNavigate } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { useSession } from "../auth/session";
import { Composer } from "./Composer";

export function ComposePage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { data: session, isPending } = useSession();
  if (isPending) return null;
  if (!session) return <Navigate to="/sign-in" replace />;
  return (
    <div className="flex flex-col gap-4 p-4">
      <PageTitle>{t("composer.title")}</PageTitle>
      <Composer session={session} autoFocus onPosted={(post) => navigate(`/p/${post.id}`, { replace: true })} />
    </div>
  );
}
