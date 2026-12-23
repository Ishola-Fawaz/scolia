import { useMutation } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import { fieldErrors, FormError, formValues, Notice, TextField } from "../../components/ui/form";
import { api, ApiError } from "../../lib/api";
import { AuthLayout } from "./AuthLayout";
import { useSession, useSetSession, type Session } from "./session";

export function SignInPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const setSession = useSetSession();
  const { data: session } = useSession();
  const { notice, values } = (location.state as { notice?: string; values?: Record<string, string> } | null) ?? {};
  const signIn = useMutation({
    mutationFn: (body: Record<string, string>) => api<Session>("/auth/login", { method: "POST", body }),
    onSuccess: (session) => {
      setSession(session);
      // Signing in within 30 days of deleting the account keeps it: say so where it's managed.
      if (session.reopened) navigate("/account", { replace: true, state: { notice: "account.reopened" } });
      else navigate(session.profile ? "/" : "/welcome", { replace: true });
    },
  });
  // Only for someone who arrives signed in: after signing in here, onSuccess decides where to go.
  // (The mutation turns "success" after onSuccess has run, so a redirect on that would win.)
  if (session && signIn.isIdle) return <Navigate to="/" replace />;
  const errors = fieldErrors(signIn.error);
  const suspended = signIn.error instanceof ApiError && signIn.error.code === "account_suspended";

  return (
    <AuthLayout title={t("auth.signIn.title")}>
      {notice && <Notice>{t(notice, values ?? {})}</Notice>}
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          signIn.mutate(formValues(event.currentTarget));
        }}
      >
        <FormError error={signIn.error && !Object.keys(errors).length ? signIn.error : null} />
        {suspended && (
          <Link className="text-body underline" to="/appeal">
            {t("appealSuspension.link")}
          </Link>
        )}
        <TextField label={t("auth.email")} name="email" type="email" autoComplete="email" required error={errors.email} />
        <TextField
          label={t("auth.password")}
          name="password"
          type="password"
          autoComplete="current-password"
          required
          error={errors.password}
        />
        <button className="sc-btn sc-btn-primary" type="submit" disabled={signIn.isPending} data-cursor="link">
          {signIn.isPending ? t("auth.signIn.pending") : t("auth.signIn.submit")}
        </button>
      </form>
      <div className="flex flex-col gap-2 text-body">
        <Link className="underline" to="/forgot-password">
          {t("auth.signIn.forgot")}
        </Link>
        <p className="text-ink-muted">
          {t("auth.signIn.new")}{" "}
          <Link className="text-ink underline" to="/join">
            {t("auth.join.link")}
          </Link>
        </p>
      </div>
    </AuthLayout>
  );
}
