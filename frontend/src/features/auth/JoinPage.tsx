import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate } from "react-router";
import { CheckField, fieldErrors, FormError, formValues, Notice, TextField } from "../../components/ui/form";
import { api } from "../../lib/api";
import { AuthLayout } from "./AuthLayout";
import { useSession } from "./session";

export function JoinPage() {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const [email, setEmail] = useState("");
  const join = useMutation({
    mutationFn: (body: object) => api("/auth/register", { method: "POST", body }),
  });
  const resend = useMutation({
    mutationFn: () => api("/auth/resend-verification", { method: "POST", body: { email } }),
  });
  if (session) return <Navigate to="/" replace />;

  if (join.isSuccess) {
    return (
      <AuthLayout title={t("auth.checkEmail.title")} intro={t("auth.checkEmail.body", { email })}>
        {resend.isSuccess && <Notice>{t("auth.checkEmail.resent")}</Notice>}
        <FormError error={resend.error} />
        <button
          className="sc-btn sc-btn-quiet self-start"
          type="button"
          disabled={resend.isPending}
          onClick={() => resend.mutate()}
          data-cursor="link"
        >
          {t("auth.checkEmail.resend")}
        </button>
      </AuthLayout>
    );
  }

  const errors = fieldErrors(join.error);
  return (
    <AuthLayout title={t("auth.join.title")} intro={t("auth.join.intro")}>
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          const values = formValues(event.currentTarget);
          setEmail(values.email ?? "");
          join.mutate({
            email: values.email,
            password: values.password,
            age_confirmed: values.age_confirmed === "on",
            policies_accepted: values.policies_accepted === "on",
          });
        }}
      >
        <FormError error={join.error && !Object.keys(errors).length ? join.error : null} />
        <TextField label={t("auth.email")} name="email" type="email" autoComplete="email" required error={errors.email} />
        <TextField
          label={t("auth.password")}
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={10}
          required
          hint={t("auth.passwordHint")}
          error={errors.password}
        />
        <CheckField name="age_confirmed" label={t("auth.join.age")} error={errors.age_confirmed} />
        <CheckField name="policies_accepted" label={t("auth.join.policies")} error={errors.policies_accepted} />
        <button className="sc-btn sc-btn-primary" type="submit" disabled={join.isPending} data-cursor="link">
          {join.isPending ? t("auth.join.pending") : t("auth.join.submit")}
        </button>
      </form>
      <p className="text-body text-ink-muted">
        {t("auth.join.existing")}{" "}
        <Link className="text-ink underline" to="/sign-in">
          {t("auth.signIn.link")}
        </Link>
      </p>
    </AuthLayout>
  );
}
