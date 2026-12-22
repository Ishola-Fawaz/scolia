import { useMutation } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router";
import { fieldErrors, FormError, formValues, Notice, TextField } from "../../components/ui/form";
import { api } from "../../lib/api";
import { AuthLayout } from "./AuthLayout";
import { useSetSession } from "./session";

export function ForgotPasswordPage() {
  const { t } = useTranslation();
  const request = useMutation({
    mutationFn: (body: Record<string, string>) => api("/auth/password-reset", { method: "POST", body }),
  });
  const errors = fieldErrors(request.error);
  return (
    <AuthLayout title={t("auth.forgot.title")} intro={t("auth.forgot.intro")}>
      {request.isSuccess ? (
        <Notice>{t("auth.forgot.sent")}</Notice>
      ) : (
        <form
          className="flex flex-col gap-4"
          noValidate
          onSubmit={(event) => {
            event.preventDefault();
            request.mutate(formValues(event.currentTarget));
          }}
        >
          <FormError error={request.error && !Object.keys(errors).length ? request.error : null} />
          <TextField label={t("auth.email")} name="email" type="email" autoComplete="email" required error={errors.email} />
          <button className="sc-btn sc-btn-primary" type="submit" disabled={request.isPending} data-cursor="link">
            {t("auth.forgot.submit")}
          </button>
        </form>
      )}
      <Link className="text-body underline" to="/sign-in">
        {t("auth.backToSignIn")}
      </Link>
    </AuthLayout>
  );
}

export function ResetPasswordPage() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const setSession = useSetSession();
  const reset = useMutation({
    mutationFn: (password: string) =>
      api("/auth/password-reset/confirm", { method: "POST", body: { token: params.get("token") ?? "", password } }),
    onSuccess: () => {
      setSession(null); // Every session ends when the password changes.
      navigate("/sign-in", { replace: true, state: { notice: "auth.reset.done" } });
    },
  });
  const errors = fieldErrors(reset.error);
  return (
    <AuthLayout title={t("auth.reset.title")}>
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          reset.mutate(formValues(event.currentTarget).password ?? "");
        }}
      >
        <FormError error={reset.error && !errors.password ? reset.error : null} />
        <TextField
          label={t("auth.reset.password")}
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={10}
          required
          hint={t("auth.passwordHint")}
          error={errors.password}
        />
        <button className="sc-btn sc-btn-primary" type="submit" disabled={reset.isPending} data-cursor="link">
          {t("auth.reset.submit")}
        </button>
      </form>
      {reset.error && !errors.password && (
        <Link className="text-body underline" to="/forgot-password">
          {t("auth.reset.again")}
        </Link>
      )}
    </AuthLayout>
  );
}
