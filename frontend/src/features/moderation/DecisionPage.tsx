import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError, Notice, TextArea } from "../../components/ui/form";
import { api, ApiError } from "../../lib/api";
import { useSession } from "../auth/session";
import { CopyrightDecision } from "../copyright/CounterNotice";
import { REASON_MAX, REASON_MIN, type Appeal, type Decision } from "./types";

/**
 * A moderator's decision, as the member it affects sees it: what was decided and why, and an
 * appeal, which someone other than the moderator who decided reviews.
 */
export function DecisionPage() {
  const { t, i18n } = useTranslation();
  const { actionId = "" } = useParams();
  const { data: session, isPending } = useSession();
  const decision = useQuery({
    queryKey: ["decision", actionId],
    queryFn: () => api<Decision>(`/decisions/${actionId}`),
    enabled: Boolean(session?.profile),
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 1,
  });
  if (isPending) return null;
  if (!session) return <Navigate to="/sign-in" replace />;
  if (decision.isPending) return <div className="sc-skel m-4 w-2/3" aria-busy="true" />;
  if (decision.isError) {
    const missing = decision.error instanceof ApiError && decision.error.status === 404;
    return (
      <div className="flex flex-col items-start gap-3 px-4 py-6">
        {missing ? (
          <>
            <h1 className="text-title">{t("decision.missingTitle")}</h1>
            <p className="text-body text-ink-muted">{t("decision.missingBody")}</p>
          </>
        ) : (
          <FormError error={decision.error} />
        )}
        <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/notifications">
          {t("nav.notifications")}
        </Link>
      </div>
    );
  }
  const d = decision.data;
  const when = new Date(d.created_at).toLocaleDateString(i18n.language, { day: "numeric", month: "long", year: "numeric" });
  return (
    <div className="flex flex-col gap-5 px-4 py-6">
      <div>
        <PageTitle>{t(`decision.title.${d.action}`, { what: t(`notifications.target.${d.target_type}`) })}</PageTitle>
        <p className="text-meta mt-1 text-ink-muted">
          {d.community ? t("decision.byCommunity", { community: d.community, date: when }) : t("decision.byScolia", { date: when })}
        </p>
      </div>
      {d.excerpt && <blockquote className="text-body rounded-md bg-surface-sunken px-3 py-2 whitespace-pre-line">{d.excerpt}</blockquote>}
      <div className="flex flex-col gap-1">
        <h2 className="text-body-strong">{t("decision.why")}</h2>
        <p className="text-body">{d.note ?? t("decision.noNote")}</p>
      </div>
      {d.copyright ? (
        <CopyrightDecision decision={d} />
      ) : d.appeal ? (
        <AppealStatus appeal={d.appeal} />
      ) : d.can_appeal ? (
        <AppealForm decision={d} />
      ) : (
        <p className="text-body text-ink-muted">{t("decision.noLongerApplies")}</p>
      )}
    </div>
  );
}

function AppealForm({ decision }: { decision: Decision }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("");
  const send = useMutation({
    mutationFn: () => api<Decision>(`/decisions/${decision.id}/appeal`, { method: "POST", body: { reason } }),
    onSuccess: (updated) => queryClient.setQueryData(["decision", decision.id], updated),
  });
  const length = reason.trim().length;
  return (
    <form
      className="flex flex-col gap-3 border-t border-line pt-5"
      onSubmit={(event) => {
        event.preventDefault();
        send.mutate();
      }}
    >
      <h2 className="text-body-strong">{t("decision.appealTitle")}</h2>
      <p className="text-meta text-ink-muted">{t("decision.appealHint")}</p>
      <FormError error={send.error} />
      <TextArea label={t("decision.reason")} value={reason} rows={5} maxLength={REASON_MAX} onChange={(event) => setReason(event.target.value)} />
      <div className="flex items-center justify-end gap-3">
        <span className="sc-composer-count">
          {reason.length} / {REASON_MAX}
        </span>
        <button className="sc-btn sc-btn-primary" type="submit" disabled={length < REASON_MIN || send.isPending}>
          {t("decision.submit")}
        </button>
      </div>
    </form>
  );
}

function AppealStatus({ appeal }: { appeal: Appeal }) {
  const { t } = useTranslation();
  return (
    <section className="flex flex-col gap-3 border-t border-line pt-5" aria-labelledby="appeal-status">
      <h2 id="appeal-status" className="text-body-strong">
        {t("decision.yourAppeal")}
      </h2>
      <Notice>{t(`decision.status.${appeal.status}`)}</Notice>
      {appeal.decision_note && (
        <p className="text-body">
          <span className="text-ink-muted">{t("decision.reviewerNote")}</span> {appeal.decision_note}
        </p>
      )}
      {appeal.reason && <p className="text-body text-ink-muted whitespace-pre-line">“{appeal.reason}”</p>}
    </section>
  );
}
