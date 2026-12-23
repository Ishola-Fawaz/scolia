import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useNavigate, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError, TextArea, TextField, fieldErrors } from "../../components/ui/form";
import { api } from "../../lib/api";
import { useSession } from "../auth/session";
import type { Community } from "../communities/types";
import { BODY_MAX, TITLE_MAX, type QuestionDetail } from "./types";

export function AskPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [params] = useSearchParams();
  const { data: session, isPending } = useSession();
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [community, setCommunity] = useState(params.get("community") ?? "");
  const joined = useQuery({
    queryKey: ["communities", "mine", ""],
    queryFn: () => api<Community[]>("/communities?mine=true"),
    enabled: Boolean(session?.profile),
  });
  const ask = useMutation({
    mutationFn: () =>
      api<QuestionDetail>("/questions", { method: "POST", body: { title, body, community: community || null } }),
    onSuccess: (question) => {
      void queryClient.invalidateQueries({ queryKey: ["questions"] });
      navigate(`/q/${question.id}`);
    },
  });

  if (isPending) return null;
  if (!session?.profile) return <Navigate to="/sign-in" replace />;
  const errors = fieldErrors(ask.error);
  return (
    <form
      className="flex max-w-2xl flex-col gap-4 px-4 py-6"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        ask.mutate();
      }}
    >
      <PageTitle>{t("questions.ask")}</PageTitle>
      {!Object.keys(errors).length && <FormError error={ask.error} />}
      <TextField
        label={t("questions.form.title")}
        hint={t("questions.form.titleHint")}
        value={title}
        maxLength={TITLE_MAX}
        required
        onChange={(e) => setTitle(e.target.value)}
        error={errors.title}
      />
      <TextArea
        label={t("questions.form.body")}
        hint={t("questions.form.bodyHint")}
        value={body}
        rows={8}
        maxLength={BODY_MAX}
        required
        onChange={(e) => setBody(e.target.value)}
        error={errors.body}
        data-cursor="text"
      />
      <div className="flex flex-col gap-1.5">
        <label className="text-label" htmlFor="ask-community">
          {t("questions.form.community")}
        </label>
        <select id="ask-community" className="sc-input" value={community} onChange={(e) => setCommunity(e.target.value)} aria-describedby="ask-community-hint">
          <option value="">{t("questions.form.none")}</option>
          {joined.data?.map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>
        <p id="ask-community-hint" className="text-meta text-ink-muted">
          {t("questions.form.joinHint")}
        </p>
      </div>
      <div className="flex justify-end">
        <button className="sc-btn sc-btn-primary" type="submit" disabled={!title.trim() || !body.trim() || ask.isPending}>
          {ask.isPending ? t("questions.form.posting") : t("questions.form.submit")}
        </button>
      </div>
    </form>
  );
}
