import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError } from "../../components/ui/form";
import { ConfirmDialog } from "../../components/ui/Modal";
import { api } from "../../lib/api";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";

type Report = {
  id: string;
  target_type: "post" | "comment" | "user";
  target_id: string;
  reason: string;
  details: string | null;
  created_at: string;
  reporter: string;
  target_author: string | null;
  target_excerpt: string | null;
  target_status: string;
  post_id: string | null;
  question_id: string | null;
  open_reports_on_target: number;
};
type Action = "remove" | "suspend" | "dismiss";

export function ModerationPage() {
  const { t } = useTranslation();
  const { data: session, isPending } = useSession();
  const moderator = session?.user.role === "moderator" || session?.user.role === "admin";
  const reports = useQuery({
    queryKey: ["moderation"],
    queryFn: () => api<Report[]>("/moderation/reports"),
    enabled: moderator,
  });
  if (isPending) return null;
  if (!moderator) return <Navigate to="/" replace />;

  return (
    <div>
      <div className="border-b border-line px-4 py-4">
        <PageTitle>{t("nav.moderation")}</PageTitle>
        <p className="text-meta mt-1 text-ink-muted">{t("moderation.intro")}</p>
      </div>
      {reports.isPending && <div className="sc-skel m-4 w-2/3" />}
      {reports.isError && (
        <div className="p-4">
          <FormError error={reports.error} />
        </div>
      )}
      {reports.isSuccess && !reports.data.length && <p className="text-body px-4 py-8 text-ink-muted">{t("moderation.empty")}</p>}
      <ul>
        {reports.data?.map((report) => (
          <ReportRow key={report.id} report={report} />
        ))}
      </ul>
    </div>
  );
}

function ReportRow({ report }: { report: Report }) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState<Action | null>(null);
  const resolve = useMutation({
    mutationFn: (action: Action) => api(`/moderation/reports/${report.id}/resolve`, { method: "POST", body: { action } }),
    onSuccess: () => {
      setConfirming(null);
      void queryClient.invalidateQueries({ queryKey: ["moderation"] });
    },
  });
  const strong: Action = report.target_type === "user" ? "suspend" : "remove";
  return (
    <li className="flex flex-col gap-2 border-b border-line p-4">
      <p className="text-meta text-ink-muted">
        {t(`moderation.target.${report.target_type}`)} · {t(`report.reasons.${report.reason}`)} · @{report.reporter} ·{" "}
        {shortTime(report.created_at, Date.now(), i18n.language)}
        {report.open_reports_on_target > 1 && ` · ${t("moderation.count", { count: report.open_reports_on_target })}`}
      </p>
      {report.target_author && (
        <p className="text-body-strong">
          <Link to={`/u/${report.target_author}`} className="hover:underline">
            @{report.target_author}
          </Link>
        </p>
      )}
      {report.target_excerpt && <blockquote className="text-body rounded-md bg-surface-sunken px-3 py-2 whitespace-pre-line">{report.target_excerpt}</blockquote>}
      {report.details && <p className="text-body text-ink-muted">“{report.details}”</p>}
      {report.question_id && (
        <Link className="text-meta underline" to={`/q/${report.question_id}`}>
          {t("moderation.view")}
        </Link>
      )}
      {report.post_id && (
        <Link className="text-meta underline" to={`/p/${report.post_id}`}>
          {t("moderation.view")}
        </Link>
      )}
      <FormError error={resolve.error} />
      <div className="flex gap-2">
        <button className="sc-btn sc-btn-outline sc-btn-sm" type="button" onClick={() => setConfirming(strong)}>
          {t(`moderation.actions.${strong}`)}
        </button>
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled={resolve.isPending} onClick={() => resolve.mutate("dismiss")}>
          {t("moderation.actions.dismiss")}
        </button>
      </div>
      <AnimatePresence>
        {confirming && (
          <ConfirmDialog
            key="confirm"
            title={t(`moderation.confirm.${confirming}`)}
            body={t("moderation.confirmBody")}
            confirm={t(`moderation.actions.${confirming}`)}
            cancel={t("common.cancel")}
            danger
            pending={resolve.isPending}
            onConfirm={() => resolve.mutate(confirming)}
            onClose={() => setConfirming(null)}
          />
        )}
      </AnimatePresence>
    </li>
  );
}
