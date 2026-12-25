import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { FormError } from "../../components/ui/form";
import { api } from "../../lib/api";
import { shortTime } from "../../lib/time";
import { NoteDialog } from "../moderation/NoteDialog";

export type CopyrightNotice = {
  id: string;
  reference: string;
  status: "open" | "actioned" | "rejected" | "restored";
  created_at: string;
  claimant_name: string;
  claimant_email: string;
  relationship: "owner" | "agent";
  work: string;
  signature: string;
  resource_title: string;
  resource: { id: string; title: string; status: string; uploader: string; uploader_strikes: number } | null;
  note: string | null;
  handled_by: string | null;
  handled_at: string | null;
  counter_notice: { name: string; contact: string; statement: string; created_at: string } | null;
};

type Action = "takedown" | "reject" | "restore";

/** Admins' queue of copyright notices: open ones first, then recently handled ones. */
export function CopyrightNotices() {
  const { t } = useTranslation();
  const notices = useQuery({ queryKey: ["copyright"], queryFn: () => api<CopyrightNotice[]>("/copyright/notices") });
  if (notices.isPending) return <div className="sc-skel m-4 w-2/3" />;
  if (notices.isError) {
    return (
      <div className="p-4">
        <FormError error={notices.error} />
      </div>
    );
  }
  if (!notices.data.length) return <p className="text-body px-4 py-8 text-ink-muted">{t("copyright.admin.empty")}</p>;
  return (
    <ul>
      {notices.data.map((notice) => (
        <NoticeRow key={notice.id} notice={notice} />
      ))}
    </ul>
  );
}

function NoticeRow({ notice: n }: { notice: CopyrightNotice }) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState<Action | null>(null);
  const act = (action: Action, note: string | null) =>
    api(`/copyright/notices/${n.id}/${action}`, { method: "POST", body: { note: note ?? "" } }).then(() =>
      queryClient.invalidateQueries({ queryKey: ["copyright"] }),
    );
  const when = (iso: string) => shortTime(iso, Date.now(), i18n.language);
  return (
    <li className="flex flex-col gap-2 border-b border-line p-4">
      <p className="text-meta text-ink-muted">
        {n.reference} · {t(`copyright.admin.status.${n.status}`)} · {when(n.created_at)}
        {n.handled_by && ` · @${n.handled_by}`}
      </p>
      <p className="text-body-strong">
        {n.resource ? (
          <Link className="hover:underline" to={`/r/${n.resource.id}`}>
            {n.resource.title}
          </Link>
        ) : (
          t("copyright.admin.gone", { title: n.resource_title })
        )}
      </p>
      {n.resource && (
        <p className="text-meta text-ink-muted">
          {t("copyright.admin.uploader", { username: n.resource.uploader, count: n.resource.uploader_strikes })}
        </p>
      )}
      <dl className="text-body grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
        <dt className="text-ink-muted">{t("copyright.admin.from")}</dt>
        <dd>
          {n.claimant_name} ({t(`copyright.relationships.${n.relationship}`)}) · {n.claimant_email}
        </dd>
        <dt className="text-ink-muted">{t("copyright.admin.work")}</dt>
        <dd className="whitespace-pre-line">{n.work}</dd>
        <dt className="text-ink-muted">{t("copyright.admin.signed")}</dt>
        <dd>{n.signature}</dd>
        {n.note && (
          <>
            <dt className="text-ink-muted">{t("copyright.admin.note")}</dt>
            <dd>{n.note}</dd>
          </>
        )}
      </dl>
      {n.counter_notice && (
        <div className="flex flex-col gap-1 rounded-md bg-surface-sunken px-3 py-2">
          <p className="text-body-strong">{t("copyright.admin.counter", { date: when(n.counter_notice.created_at) })}</p>
          <p className="text-body">
            {n.counter_notice.name} · {n.counter_notice.contact}
          </p>
          <p className="text-body whitespace-pre-line">“{n.counter_notice.statement}”</p>
          <p className="text-meta text-ink-muted">{t("copyright.admin.counterHint")}</p>
        </div>
      )}
      <div className="flex gap-2">
        {n.status === "open" && n.resource && (
          <button className="sc-btn sc-btn-outline sc-btn-sm" type="button" onClick={() => setConfirming("takedown")}>
            {t("copyright.admin.actions.takedown")}
          </button>
        )}
        {n.status === "open" && (
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setConfirming("reject")}>
            {t("copyright.admin.actions.reject")}
          </button>
        )}
        {n.status === "actioned" && n.resource && (
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setConfirming("restore")}>
            {t("copyright.admin.actions.restore")}
          </button>
        )}
      </div>
      <AnimatePresence>
        {confirming && (
          <NoteDialog
            key="confirm"
            title={t(`copyright.admin.confirm.${confirming}`)}
            body={t(`copyright.admin.confirmBody.${confirming}`)}
            confirm={t(`copyright.admin.actions.${confirming}`)}
            danger={confirming === "takedown"}
            onConfirm={(note) => act(confirming, note)}
            onClose={() => setConfirming(null)}
          />
        )}
      </AnimatePresence>
    </li>
  );
}
