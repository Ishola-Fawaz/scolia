import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { CheckField, FormError, Notice, TextArea, TextField, fieldErrors } from "../../components/ui/form";
import { api } from "../../lib/api";

const WORK_MAX = 2000;

/** The public notice-and-takedown form (ARCHITECTURE.md 10.3). No account is needed. */
export function CopyrightNoticePage() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const given = params.get("resource");
  const [resource, setResource] = useState(given ? `${window.location.origin}/r/${given}` : "");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [relationship, setRelationship] = useState<"owner" | "agent" | "">("");
  const [work, setWork] = useState("");
  const [goodFaith, setGoodFaith] = useState(false);
  const [accurate, setAccurate] = useState(false);
  const [signature, setSignature] = useState("");
  const send = useMutation({
    mutationFn: () =>
      api<{ reference: string }>("/copyright-notices", {
        method: "POST",
        body: {
          resource,
          claimant_name: name,
          claimant_email: email,
          relationship,
          work,
          good_faith: goodFaith,
          accurate,
          signature,
        },
      }),
  });

  if (send.isSuccess) {
    return (
      <div className="flex max-w-2xl flex-col gap-4 px-4 py-6">
        <PageTitle>{t("copyright.sentTitle")}</PageTitle>
        <Notice>{t("copyright.sent", { reference: send.data.reference })}</Notice>
        <Link className="sc-btn sc-btn-quiet sc-btn-sm self-start" to="/library">
          {t("library.title")}
        </Link>
      </div>
    );
  }
  const errors = fieldErrors(send.error);
  const ready = resource.trim() && name.trim() && email.trim() && relationship && work.trim().length >= 10 && goodFaith && accurate && signature.trim();
  return (
    <form
      className="flex max-w-2xl flex-col gap-5 px-4 py-6"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        if (ready) send.mutate();
      }}
    >
      <div className="flex flex-col gap-2">
        <PageTitle>{t("copyright.title")}</PageTitle>
        <p className="text-body text-ink-muted">{t("copyright.intro")}</p>
        <p className="text-meta text-ink-muted">{t("copyright.otherProblems")}</p>
      </div>
      {!Object.keys(errors).length && <FormError error={send.error} />}
      <TextField
        label={t("copyright.resource")}
        hint={t("copyright.resourceHint")}
        value={resource}
        maxLength={500}
        onChange={(event) => setResource(event.target.value)}
        error={errors.resource}
      />
      <TextArea
        label={t("copyright.work")}
        hint={t("copyright.workHint")}
        value={work}
        rows={4}
        maxLength={WORK_MAX}
        onChange={(event) => setWork(event.target.value)}
        error={errors.work}
      />
      <TextField label={t("copyright.name")} value={name} maxLength={200} autoComplete="name" onChange={(event) => setName(event.target.value)} error={errors.claimant_name} />
      <TextField
        label={t("copyright.email")}
        hint={t("copyright.emailHint")}
        type="email"
        value={email}
        maxLength={254}
        autoComplete="email"
        onChange={(event) => setEmail(event.target.value)}
        error={errors.claimant_email}
      />
      <fieldset className="flex flex-col gap-2">
        <legend className="text-label mb-2">{t("copyright.relationship")}</legend>
        {(["owner", "agent"] as const).map((value) => (
          <label key={value} className="text-body flex items-center gap-2">
            <input type="radio" name="relationship" className="sc-check" checked={relationship === value} onChange={() => setRelationship(value)} />
            {t(`copyright.relationships.${value}`)}
          </label>
        ))}
      </fieldset>
      <CheckField label={t("copyright.goodFaith")} checked={goodFaith} onChange={(event) => setGoodFaith(event.target.checked)} error={errors.good_faith} />
      <CheckField label={t("copyright.accurate")} checked={accurate} onChange={(event) => setAccurate(event.target.checked)} error={errors.accurate} />
      <TextField
        label={t("copyright.signature")}
        hint={t("copyright.signatureHint")}
        value={signature}
        maxLength={200}
        onChange={(event) => setSignature(event.target.value)}
        error={errors.signature}
      />
      <p className="text-meta text-ink-muted">{t("copyright.whatHappens")}</p>
      <div className="flex justify-end">
        <button className="sc-btn sc-btn-primary" type="submit" disabled={!ready || send.isPending}>
          {send.isPending ? t("copyright.sending") : t("copyright.submit")}
        </button>
      </div>
    </form>
  );
}
