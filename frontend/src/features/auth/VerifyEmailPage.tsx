import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router";
import { FormError } from "../../components/ui/form";
import { api } from "../../lib/api";
import { AuthLayout } from "./AuthLayout";
import { useSetSession, type Session } from "./session";

export function VerifyEmailPage() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const setSession = useSetSession();
  const token = params.get("token") ?? "";
  const verify = useMutation({
    mutationFn: () => api<Session>("/auth/verify-email", { method: "POST", body: { token } }),
    onSuccess: (session) => {
      setSession(session);
      navigate(session.profile ? "/" : "/welcome", { replace: true });
    },
  });
  // Links work once, so never send the token twice (React runs effects twice in development).
  const sent = useRef(false);
  useEffect(() => {
    if (sent.current || !token) return;
    sent.current = true;
    verify.mutate();
  }, [token, verify]);

  return (
    <AuthLayout title={t("auth.verify.title")}>
      {!token || verify.isError ? (
        <>
          <FormError error={verify.error ?? new Error()} />
          <Link className="sc-btn sc-btn-quiet self-start" to="/sign-in">
            {t("auth.verify.again")}
          </Link>
        </>
      ) : (
        <p className="text-body text-ink-muted" role="status">
          {t("auth.verify.pending")}
        </p>
      )}
    </AuthLayout>
  );
}
