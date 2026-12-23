import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useNavigate } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { fieldErrors, FormError, formValues, TextArea, TextField } from "../../components/ui/form";
import { api } from "../../lib/api";
import { SESSION_KEY, useSession, type Session } from "../auth/session";
import type { Interest, Profile } from "./types";

/** Onboarding (/welcome) and later edits (/profile/edit) share one form. */
export function ProfileFormPage({ mode }: { mode: "welcome" | "edit" }) {
  const { t } = useTranslation();
  const { data: session, isPending } = useSession();
  if (isPending) return null;
  if (!session) return <Navigate to="/sign-in" replace />;
  if (mode === "welcome" && session.profile) return <Navigate to="/" replace />;
  if (mode === "edit" && !session.profile) return <Navigate to="/welcome" replace />;
  return <ProfileForm mode={mode} session={session} t={t} />;
}

function ProfileForm({
  mode,
  session,
  t,
}: {
  mode: "welcome" | "edit";
  session: Session;
  t: ReturnType<typeof useTranslation>["t"];
}) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const current = session.profile;
  const [chosen, setChosen] = useState(() => new Set(current?.interests.map((i) => i.slug) ?? []));
  const interests = useQuery({ queryKey: ["interests"], queryFn: () => api<Interest[]>("/interests") });
  const save = useMutation({
    mutationFn: (body: object) => api<Profile>("/profiles/me", { method: "PUT", body }),
    onSuccess: (profile) => {
      queryClient.setQueryData<Session | null>(SESSION_KEY, (old) => (old ? { ...old, profile } : old));
      queryClient.setQueryData(["profile", profile.username], profile);
      // New members go to Home (the guard above would send them there anyway); edits go back to the profile.
      navigate(mode === "welcome" ? "/" : `/u/${profile.username}`, { replace: mode === "welcome" });
    },
  });
  const errors = fieldErrors(save.error);
  const toggle = (slug: string) =>
    setChosen((old) => {
      const next = new Set(old);
      if (next.has(slug)) next.delete(slug);
      else if (next.size < 10) next.add(slug);
      return next;
    });

  return (
    <div className="mx-auto flex max-w-[480px] flex-col gap-6 px-4 py-8">
      <div className="flex flex-col gap-2">
        <PageTitle>{t(`profile.form.${mode}Title`)}</PageTitle>
        {mode === "welcome" && <p className="text-body text-ink-muted">{t("profile.form.welcomeIntro")}</p>}
      </div>
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate({ ...formValues(event.currentTarget), interests: [...chosen] });
        }}
      >
        <FormError error={save.error && !Object.keys(errors).length ? save.error : null} />
        <TextField
          label={t("profile.form.username")}
          name="username"
          defaultValue={current?.username}
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          required
          hint={t("profile.form.usernameHint")}
          error={errors.username}
        />
        <TextField
          label={t("profile.form.displayName")}
          name="display_name"
          defaultValue={current?.display_name ?? ""}
          maxLength={50}
          hint={t("profile.form.optional")}
          error={errors.display_name}
        />
        <TextField
          label={t("profile.form.institution")}
          name="institution"
          defaultValue={current?.institution ?? ""}
          maxLength={120}
          hint={t("profile.form.optional")}
          error={errors.institution}
        />
        <TextArea
          label={t("profile.form.bio")}
          name="bio"
          defaultValue={current?.bio ?? ""}
          maxLength={300}
          rows={3}
          error={errors.bio}
        />
        <fieldset className="flex flex-col gap-2">
          <legend className="text-label mb-2">{t("profile.form.interests")}</legend>
          <p className="text-meta text-ink-muted">{t("profile.form.interestsHint")}</p>
          {interests.isPending && <div className="sc-skel h-7 w-2/3" />}
          {interests.isError && <FormError error={interests.error} />}
          <div className="flex flex-wrap gap-2">
            {interests.data?.map((interest) => (
              <button
                key={interest.slug}
                type="button"
                className="sc-chip"
                aria-pressed={chosen.has(interest.slug)}
                onClick={() => toggle(interest.slug)}
                data-cursor="link"
              >
                {interest.name}
              </button>
            ))}
          </div>
          {errors.interests && <p className="text-meta text-danger">{errors.interests}</p>}
        </fieldset>
        <button className="sc-btn sc-btn-primary" type="submit" disabled={save.isPending} data-cursor="link">
          {save.isPending ? t("profile.form.saving") : t(`profile.form.${mode}Submit`)}
        </button>
      </form>
    </div>
  );
}
