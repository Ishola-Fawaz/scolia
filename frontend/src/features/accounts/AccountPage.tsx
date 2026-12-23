import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useLocation, useNavigate } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { fieldErrors, FormError, formValues, Notice, TextField } from "../../components/ui/form";
import { Modal } from "../../components/ui/Modal";
import { api } from "../../lib/api";
import { SESSION_KEY, useSession, useSetSession } from "../auth/session";

/** Your data and your account: download a copy of it, or delete it (ARCHITECTURE.md 10.1). */
export function AccountPage() {
  const { t } = useTranslation();
  const location = useLocation();
  const { data: session, isPending } = useSession();
  const [deleting, setDeleting] = useState(false);
  // Set as the account closes, so this page doesn't send them to sign in without the notice
  // DeleteDialog sends them there with.
  const closed = useRef(false);
  const notice = (location.state as { notice?: string } | null)?.notice;
  if (isPending) return null;
  if (!session) return closed.current ? null : <Navigate to="/sign-in" replace />;
  return (
    <div>
      <div className="border-b border-line px-4 py-4">
        <PageTitle>{t("account.title")}</PageTitle>
        <p className="text-meta mt-1 text-ink-muted">{session.user.email}</p>
      </div>
      {notice && (
        <div className="px-4 pt-4">
          <Notice>{t(notice)}</Notice>
        </div>
      )}
      <section aria-labelledby="account-export" className="flex flex-col items-start gap-2 border-b border-line px-4 py-5">
        <h2 id="account-export" className="text-body-strong">
          {t("account.export.title")}
        </h2>
        <p className="text-body text-ink-muted">{t("account.export.body")}</p>
        {/* A plain link: the server sends the file as a download, with your session cookie. */}
        <a className="sc-btn sc-btn-outline sc-btn-sm" href="/api/v1/account/export" download data-cursor="link">
          {t("account.export.action")}
        </a>
      </section>
      <section aria-labelledby="account-delete" className="flex flex-col items-start gap-2 px-4 py-5">
        <h2 id="account-delete" className="text-body-strong">
          {t("account.delete.title")}
        </h2>
        <p className="text-body text-ink-muted">{t("account.delete.body")}</p>
        <button className="sc-btn sc-btn-danger sc-btn-sm" type="button" onClick={() => setDeleting(true)}>
          {t("account.delete.action")}
        </button>
      </section>
      <AnimatePresence>
        {deleting && <DeleteDialog key="delete" onClosed={() => (closed.current = true)} onClose={() => setDeleting(false)} />}
      </AnimatePresence>
    </div>
  );
}

function DeleteDialog({ onClosed, onClose }: { onClosed: () => void; onClose: () => void }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const setSession = useSetSession();
  const close = useMutation({
    mutationFn: (body: Record<string, string>) => api<{ erase_on: string }>("/account/deletion", { method: "POST", body }),
    onSuccess: ({ erase_on }) => {
      onClosed();
      setSession(null);
      // Nothing of theirs stays on screen, or in memory.
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== SESSION_KEY[0] });
      const date = new Date(erase_on).toLocaleDateString(i18n.language, { day: "numeric", month: "long", year: "numeric" });
      navigate("/sign-in", { replace: true, state: { notice: "account.delete.done", values: { date } } });
    },
  });
  const errors = fieldErrors(close.error);
  return (
    <Modal title={t("account.delete.confirmTitle")} onClose={onClose}>
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          close.mutate(formValues(event.currentTarget));
        }}
      >
        <p className="text-body text-ink-muted">{t("account.delete.confirmBody")}</p>
        <FormError error={close.error && !Object.keys(errors).length ? close.error : null} />
        <TextField
          label={t("auth.password")}
          name="password"
          type="password"
          autoComplete="current-password"
          required
          error={errors.password}
        />
        <div className="flex justify-end gap-2">
          <button className="sc-btn sc-btn-quiet" type="button" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button className="sc-btn sc-btn-danger" type="submit" disabled={close.isPending}>
            {t("account.delete.submit")}
          </button>
        </div>
      </form>
    </Modal>
  );
}
