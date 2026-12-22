import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router";
import { FormError, TextArea, TextField, fieldErrors, formValues } from "../../components/ui/form";
import { Modal } from "../../components/ui/Modal";
import { Tabs } from "../../components/ui/Tabs";
import { api } from "../../lib/api";
import { useSession } from "../auth/session";
import { PostSkeleton } from "../posts/PostList";
import { JoinButton } from "./JoinButton";
import type { Community } from "./types";

const TABS = ["all", "mine"] as const;
type Tab = (typeof TABS)[number];

export function CommunitiesPage() {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState("");
  const [starting, setStarting] = useState(false);
  const tab: Tab = session?.profile && params.get("tab") === "mine" ? "mine" : "all";
  const term = q.trim();
  const list = useQuery({
    queryKey: ["communities", tab, term],
    queryFn: () => {
      const query = new URLSearchParams({ ...(term && { q: term }), ...(tab === "mine" && { mine: "true" }) }).toString();
      return api<Community[]>(query ? `/communities?${query}` : "/communities");
    },
  });

  return (
    <div className="flex flex-col gap-4 px-4 py-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-title">{t("communities.title")}</h1>
          <p className="text-body text-ink-muted">{t("communities.intro")}</p>
        </div>
        {session?.profile && (
          <button className="sc-btn sc-btn-outline sc-btn-sm" type="button" onClick={() => setStarting(true)}>
            {t("communities.start")}
          </button>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <label className="sc-search min-w-0 flex-1">
          <Search className="sc-icon" aria-hidden />
          <input type="search" aria-label={t("communities.search")} placeholder={t("communities.search")} value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        {session?.profile && (
          <Tabs
            tabs={TABS}
            value={tab}
            label={t("communities.label")}
            render={(name) => t(`communities.tabs.${name}`)}
            onChange={(name) => setParams(name === "all" ? {} : { tab: name }, { replace: true })}
          />
        )}
      </div>
      <div role={session?.profile ? "tabpanel" : undefined}>
        {list.isPending && <PostSkeleton />}
        {list.isError && <FormError error={list.error} />}
        {list.isSuccess && !list.data.length && <p className="text-body py-6 text-ink-muted">{t(`communities.empty.${tab}`)}</p>}
        {list.isSuccess && list.data.length > 0 && (
          <ul className="flex flex-col">
            {list.data.map((c) => (
              <li key={c.slug} className="flex items-center gap-3 border-b border-line py-3">
                <span className="sc-avatar sc-avatar-community" aria-hidden>
                  {c.symbol}
                </span>
                <div className="min-w-0 flex-1">
                  <Link className="sc-name hover:underline" to={`/c/${c.slug}`}>
                    {c.name}
                  </Link>
                  <p className="text-meta truncate text-ink-muted">
                    {t("communities.members", { count: c.member_count })}
                    {c.description && ` · ${c.description}`}
                  </p>
                </div>
                <JoinButton community={c} />
              </li>
            ))}
          </ul>
        )}
      </div>
      {starting && <StartCommunity onClose={() => setStarting(false)} />}
    </div>
  );
}

function StartCommunity({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const create = useMutation({
    mutationFn: (body: Record<string, string>) => api<Community>("/communities", { method: "POST", body }),
    onSuccess: (community) => {
      void queryClient.invalidateQueries({ queryKey: ["communities"] });
      navigate(`/c/${community.slug}`);
    },
  });
  const errors = fieldErrors(create.error);
  return (
    <Modal title={t("communities.startTitle")} onClose={onClose}>
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          create.mutate(formValues(event.currentTarget));
        }}
      >
        <p className="text-meta text-ink-muted">{t("communities.startHint")}</p>
        {!Object.keys(errors).length && <FormError error={create.error} />}
        <TextField label={t("communities.name")} name="name" required maxLength={60} error={errors.name} />
        <TextField label={t("communities.slug")} name="slug" required maxLength={40} hint={t("communities.slugHint")} error={errors.slug} />
        <TextArea label={t("communities.description")} name="description" maxLength={300} rows={3} error={errors.description} />
        <div className="flex justify-end gap-2">
          <button className="sc-btn sc-btn-quiet" type="button" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button className="sc-btn sc-btn-primary" type="submit" disabled={create.isPending}>
            {t("communities.create")}
          </button>
        </div>
      </form>
    </Modal>
  );
}
