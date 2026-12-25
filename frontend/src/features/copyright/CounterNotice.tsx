import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { CheckField, FormError, Notice, TextArea, TextField, fieldErrors } from "../../components/ui/form";
import { api } from "../../lib/api";
import type { Decision } from "../moderation/types";

/**
 * A resource taken down after a copyright notice: who sent it and what they say was copied,
 * and the counter-notice its uploader can send if it was a mistake.
 */
export function CopyrightDecision({ decision }: { decision: Decision }) {
  const { t, i18n } = useTranslation();
  const details = decision.copyright;
  if (!details) return null;
  return (
    <section className="flex flex-col gap-3 border-t border-line pt-5" aria-labelledby="copyright-notice">
      <h2 id="copyright-notice" className="text-body-strong">
        {t("decision.copyright.title")}
      </h2>
      <p className="text-body">{t("decision.copyright.from", { claimant: details.claimant })}</p>
      <blockquote className="text-body rounded-md bg-surface-sunken px-3 py-2 whitespace-pre-line">{details.work}</blockquote>
      {details.restored ? (
        <Notice>{t("decision.copyright.restored")}</Notice>
      ) : details.counter_notice ? (
        <Notice>
          {t("decision.copyright.sent", {
            date: new Date(details.counter_notice.created_at).toLocaleDateString(i18n.language, { day: "numeric", month: "long" }),
          })}
        </Notice>
      ) : details.can_counter ? (
        <CounterNoticeForm decision={decision} />
      ) : null}
    </section>
  );
}

function CounterNoticeForm({ decision }: { decision: Decision }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [contact, setContact] = useState("");
  const [statement, setStatement] = useState("");
  const [goodFaith, setGoodFaith] = useState(false);
  const [consent, setConsent] = useState(false);
  const send = useMutation({
    mutationFn: () =>
      api<Decision>(`/decisions/${decision.id}/counter-notice`, {
        method: "POST",
        body: { name, contact, statement, good_faith: goodFaith, consent },
      }),
    onSuccess: (updated) => queryClient.setQueryData(["decision", decision.id], updated),
  });
  const errors = fieldErrors(send.error);
  const ready = name.trim().length >= 2 && contact.trim().length >= 5 && statement.trim().length >= 10 && goodFaith && consent;
  return (
    <form
      className="flex flex-col gap-3"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        if (ready) send.mutate();
      }}
    >
      <h3 className="text-body-strong">{t("decision.copyright.counterTitle")}</h3>
      <p className="text-meta text-ink-muted">{t("decision.copyright.counterHint")}</p>
      {!Object.keys(errors).length && <FormError error={send.error} />}
      <TextField label={t("decision.copyright.name")} value={name} maxLength={200} autoComplete="name" onChange={(e) => setName(e.target.value)} error={errors.name} />
      <TextField
        label={t("decision.copyright.contact")}
        hint={t("decision.copyright.contactHint")}
        value={contact}
        maxLength={500}
        onChange={(e) => setContact(e.target.value)}
        error={errors.contact}
      />
      <TextArea label={t("decision.copyright.statement")} value={statement} rows={4} maxLength={2000} onChange={(e) => setStatement(e.target.value)} error={errors.statement} />
      <CheckField label={t("decision.copyright.goodFaith")} checked={goodFaith} onChange={(e) => setGoodFaith(e.target.checked)} error={errors.good_faith} />
      <CheckField label={t("decision.copyright.consent")} checked={consent} onChange={(e) => setConsent(e.target.checked)} error={errors.consent} />
      <div className="flex justify-end">
        <button className="sc-btn sc-btn-primary" type="submit" disabled={!ready || send.isPending}>
          {t("decision.copyright.submit")}
        </button>
      </div>
    </form>
  );
}
