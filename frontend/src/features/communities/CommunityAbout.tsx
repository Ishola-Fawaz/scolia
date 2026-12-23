import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar } from "../../components/ui/Avatar";
import { FormError, TextArea } from "../../components/ui/form";
import { ConfirmDialog, Modal } from "../../components/ui/Modal";
import { api } from "../../lib/api";
import { useSession } from "../auth/session";
import type { Community, Moderator } from "./types";

export const RULES_MAX = 2000;

/**
 * A community's rules and who moderates it. Its moderators, and Scolia's, can change the
 * rules and choose other members as moderators.
 */
export function CommunityAbout({ community: c }: { community: Community }) {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const [editing, setEditing] = useState(false);
  const manage =
    Boolean(session?.profile) && (c.viewer.role === "moderator" || session?.user.role === "moderator" || session?.user.role === "admin");
  return (
    <div className="flex flex-col">
      <section aria-labelledby="community-rules" className="flex flex-col items-start gap-2 border-b border-line px-4 py-5">
        <div className="flex w-full items-center justify-between gap-2">
          <h2 id="community-rules" className="text-body-strong">
            {t("communities.rules.title")}
          </h2>
          {manage && (
            <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setEditing(true)}>
              {t("communities.rules.edit")}
            </button>
          )}
        </div>
        {c.rules ? (
          <p className="text-body whitespace-pre-line">{c.rules}</p>
        ) : (
          <p className="text-body text-ink-muted">{t("communities.rules.none")}</p>
        )}
      </section>
      <Moderators community={c} manage={manage} />
      <AnimatePresence>{editing && <RulesDialog key="rules" community={c} onClose={() => setEditing(false)} />}</AnimatePresence>
    </div>
  );
}

function RulesDialog({ community: c, onClose }: { community: Community; onClose: () => void }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [rules, setRules] = useState(c.rules);
  const save = useMutation({
    mutationFn: () => api<Community>(`/communities/${c.slug}/rules`, { method: "PUT", body: { rules } }),
    onSuccess: (updated) => {
      queryClient.setQueryData(["community", c.slug], updated);
      onClose();
    },
  });
  return (
    <Modal title={t("communities.rules.editTitle")} onClose={onClose}>
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate();
        }}
      >
        <p className="text-meta text-ink-muted">{t("communities.rules.hint")}</p>
        <FormError error={save.error} />
        <TextArea label={t("communities.rules.title")} value={rules} rows={8} maxLength={RULES_MAX} onChange={(event) => setRules(event.target.value)} />
        <div className="flex justify-end gap-2">
          <button className="sc-btn sc-btn-quiet" type="button" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button className="sc-btn sc-btn-primary" type="submit" disabled={save.isPending}>
            {t("communities.rules.save")}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function Moderators({ community: c, manage }: { community: Community; manage: boolean }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const key = ["community-moderators", c.slug];
  const moderators = useQuery({ queryKey: key, queryFn: () => api<Moderator[]>(`/communities/${c.slug}/moderators`) });
  const [username, setUsername] = useState("");
  const [leaving, setLeaving] = useState<string | null>(null);
  const change = useMutation({
    mutationFn: ({ name, on }: { name: string; on: boolean }) =>
      api<Moderator[]>(`/communities/${c.slug}/moderators/${encodeURIComponent(name)}`, { method: on ? "PUT" : "DELETE" }),
    onSuccess: (list, { on }) => {
      queryClient.setQueryData(key, list);
      // Standing yourself down changes what you can do here.
      void queryClient.invalidateQueries({ queryKey: ["community", c.slug] });
      if (on) setUsername("");
      setLeaving(null);
    },
  });
  return (
    <section aria-labelledby="community-moderators" className="flex flex-col gap-3 px-4 py-5">
      <div>
        <h2 id="community-moderators" className="text-body-strong">
          {t("communities.moderators.title")}
        </h2>
        <p className="text-meta mt-1 text-ink-muted">{t("communities.moderators.hint")}</p>
      </div>
      {moderators.isPending && <div className="sc-skel w-1/2" />}
      <FormError error={moderators.error ?? change.error} />
      {moderators.isSuccess && (
        <ul className="flex flex-col gap-2">
          {moderators.data.map((person) => (
            <li key={person.username} className="flex items-center gap-3">
              <Avatar name={person.display_name ?? person.username} size="sm" />
              <Link className="text-body min-w-0 flex-1 truncate hover:underline" to={`/u/${person.username}`}>
                {person.display_name ?? person.username} <span className="text-ink-muted">@{person.username}</span>
              </Link>
              {manage && (
                <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setLeaving(person.username)}>
                  {person.username === session?.profile?.username ? t("communities.moderators.standDown") : t("communities.moderators.remove")}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {manage && (
        <form
          className="flex items-end gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            const name = username.trim().replace(/^@/, "");
            if (name) change.mutate({ name, on: true });
          }}
        >
          <label className="flex min-w-0 flex-1 flex-col gap-1.5">
            <span className="text-label">{t("communities.moderators.add")}</span>
            <input
              className="sc-input"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder={t("communities.moderators.placeholder")}
              autoComplete="off"
              data-cursor="text"
            />
          </label>
          <button className="sc-btn sc-btn-primary" type="submit" disabled={!username.trim() || change.isPending}>
            {t("communities.moderators.addSubmit")}
          </button>
        </form>
      )}
      <AnimatePresence>
        {leaving && (
          <ConfirmDialog
            key="leave"
            title={t("communities.moderators.confirmTitle", { username: leaving })}
            body={t("communities.moderators.confirmBody")}
            confirm={t("communities.moderators.remove")}
            cancel={t("common.cancel")}
            danger
            pending={change.isPending}
            onConfirm={() => change.mutate({ name: leaving, on: false })}
            onClose={() => setLeaving(null)}
          />
        )}
      </AnimatePresence>
    </section>
  );
}
