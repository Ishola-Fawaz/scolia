import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { fieldErrors, FormError, formValues, Notice, TextArea, TextField } from "../../components/ui/form";
import { api } from "../../lib/api";
import { AuthLayout } from "../auth/AuthLayout";
import { REASON_MAX, REASON_MIN } from "./types";

/** A suspended member can't sign in, so they appeal here, proving who they are with their password. */
export function SuspensionAppealPage() {
  const { t } = useTranslation();
  const [reason, setReason] = useState("");
  const send = useMutation({
    mutationFn: (body: Record<string, string>) => api("/appeals/suspension", { method: "POST", body }),
  });
  const errors = fieldErrors(send.error);
  return (
    <AuthLayout title={t("appealSuspension.title")}>
      {send.isSuccess ? (
        <>
          <Notice>{t("appealSuspension.sent")}</Notice>
          <Link className="underline" to="/sign-in">
            {t("auth.signIn.link")}
          </Link>
        </>
      ) : (
        <form
          className="flex flex-col gap-4"
          noValidate
          onSubmit={(event) => {
            event.preventDefault();
            send.mutate(formValues(event.currentTarget));
          }}
        >
          <p className="text-body text-ink-muted">{t("appealSuspension.intro")}</p>
          <FormError error={send.error && !Object.keys(errors).length ? send.error : null} />
          <TextField label={t("auth.email")} name="email" type="email" autoComplete="email" required error={errors.email} />
          <TextField
            label={t("auth.password")}
            name="password"
            type="password"
            autoComplete="current-password"
            required
            error={errors.password}
          />
          <TextArea
            label={t("decision.reason")}
            name="reason"
            rows={5}
            maxLength={REASON_MAX}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            error={errors.reason}
          />
          <button
            className="sc-btn sc-btn-primary"
            type="submit"
            disabled={reason.trim().length < REASON_MIN || send.isPending}
            data-cursor="link"
          >
            {t("decision.submit")}
          </button>
        </form>
      )}
    </AuthLayout>
  );
}
