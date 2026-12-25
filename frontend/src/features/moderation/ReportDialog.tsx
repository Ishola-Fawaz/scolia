import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { FormError, Notice } from "../../components/ui/form";
import { Modal } from "../../components/ui/Modal";
import { api } from "../../lib/api";

export type ReportTarget = { target_type: "post" | "comment" | "question" | "answer" | "resource"; target_id: string } | { target_type: "user"; username: string };

const REASONS = ["spam", "harassment", "off_topic", "misinformation", "other"] as const;
// Only an account can be reported as too young for Scolia (ARCHITECTURE.md 10.2).
const ACCOUNT_REASONS = ["spam", "harassment", "off_topic", "misinformation", "underage", "other"] as const;

export function ReportDialog({ target, onClose }: { target: ReportTarget; onClose: () => void }) {
  const { t } = useTranslation();
  const [reason, setReason] = useState<string>("");
  const [details, setDetails] = useState("");
  const send = useMutation({
    mutationFn: () => api("/reports", { method: "POST", body: { ...target, reason, details } }),
  });
  return (
    <Modal title={t(`report.title.${target.target_type}`)} onClose={onClose}>
      {send.isSuccess ? (
        <>
          <Notice>{t("report.thanks")}</Notice>
          <button className="sc-btn sc-btn-primary self-end" type="button" onClick={onClose}>
            {t("common.close")}
          </button>
        </>
      ) : (
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            send.mutate();
          }}
        >
          <FormError error={send.error} />
          <fieldset className="flex flex-col gap-2">
            <legend className="text-label mb-2">{t("report.reason")}</legend>
            {(target.target_type === "user" ? ACCOUNT_REASONS : REASONS).map((r) => (
              <label key={r} className="text-body flex items-center gap-2">
                <input type="radio" name="reason" value={r} checked={reason === r} onChange={() => setReason(r)} className="sc-check" />
                {t(`report.reasons.${r}`)}
              </label>
            ))}
          </fieldset>
          <label className="flex flex-col gap-1.5">
            <span className="text-label">{t("report.details")}</span>
            <textarea
              className="sc-input sc-textarea"
              maxLength={500}
              rows={3}
              value={details}
              onChange={(event) => setDetails(event.target.value)}
              data-cursor="text"
            />
          </label>
          <p className="text-meta text-ink-muted">{t("report.copyright")}</p>
          <div className="flex justify-end gap-2">
            <button className="sc-btn sc-btn-quiet" type="button" onClick={onClose}>
              {t("common.cancel")}
            </button>
            <button className="sc-btn sc-btn-primary" type="submit" disabled={!reason || send.isPending}>
              {t("report.submit")}
            </button>
          </div>
        </form>
      )}
    </Modal>
  );
}
