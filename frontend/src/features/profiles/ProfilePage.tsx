import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { Avatar } from "../../components/ui/Avatar";
import { FormError, Notice } from "../../components/ui/form";
import { Menu, type MenuItem } from "../../components/ui/Menu";
import { MorphButton } from "../../components/ui/MorphButton";
import { ConfirmDialog } from "../../components/ui/Modal";
import { api, ApiError } from "../../lib/api";
import { useSession, useSetSession } from "../auth/session";
import { ReportDialog } from "../moderation/ReportDialog";
import { PostList } from "../posts/PostList";
import type { ProfileDetail } from "./types";

export function ProfilePage() {
  const { t, i18n } = useTranslation();
  const { username = "" } = useParams();
  const { data: session } = useSession();
  const navigate = useNavigate();
  const setSession = useSetSession();
  const queryClient = useQueryClient();
  const [dialog, setDialog] = useState<"block" | "report" | null>(null);
  const key = ["profile", username.toLowerCase()];
  const profile = useQuery({
    queryKey: key,
    queryFn: () => api<ProfileDetail>(`/profiles/${encodeURIComponent(username)}`),
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 1,
  });
  const signOut = useMutation({
    mutationFn: () => api("/auth/logout", { method: "POST" }),
    onSuccess: () => {
      setSession(null);
      navigate("/", { replace: true });
    },
  });

  // Following shows at once, and is put back if the server refuses.
  const setFollowing = (on: boolean) =>
    queryClient.setQueryData<ProfileDetail>(key, (p) =>
      p?.viewer ? { ...p, viewer: { ...p.viewer, following: on }, follower_count: p.follower_count + (on ? 1 : -1) } : p,
    );
  const relation = useMutation({
    mutationFn: ({ path, on }: { path: "follow" | "block"; on: boolean }) =>
      api(`/profiles/${encodeURIComponent(username)}/${path}`, { method: on ? "POST" : "DELETE" }),
    onMutate: ({ path, on }) => {
      if (path === "follow") setFollowing(on);
    },
    onError: (_error, { path, on }) => {
      if (path === "follow") setFollowing(!on);
    },
    onSuccess: () => {
      setDialog(null);
      void queryClient.invalidateQueries({ queryKey: key });
      void queryClient.invalidateQueries({ queryKey: ["feed"] });
    },
  });

  if (profile.isPending) {
    return (
      <div className="flex flex-col gap-3 px-4 py-6" aria-busy="true">
        <div className="sc-skel h-[72px] w-[72px]" />
        <div className="sc-skel w-40" />
        <div className="sc-skel w-64" />
      </div>
    );
  }
  if (profile.isError) {
    const missing = profile.error instanceof ApiError && profile.error.status === 404;
    return (
      <div className="px-4 py-6">
        {missing ? (
          <>
            <h1 className="text-title">{t("profile.missingTitle")}</h1>
            <p className="text-body mt-3 text-ink-muted">{t("profile.missingBody")}</p>
          </>
        ) : (
          <FormError error={profile.error} />
        )}
      </div>
    );
  }

  const p = profile.data;
  const name = p.display_name ?? p.username;
  const own = session?.profile?.username === p.username;
  const member = Boolean(session?.profile);
  const viewer = p.viewer;
  const menu: MenuItem[] =
    member && viewer
      ? [
          viewer.blocked
            ? { label: t("profile.unblock"), onSelect: () => relation.mutate({ path: "block", on: false }) }
            : { label: t("profile.block", { username: p.username }), onSelect: () => setDialog("block"), danger: true },
          { label: t("profile.report"), onSelect: () => setDialog("report") },
        ]
      : [];
  const joined = new Date(p.joined_at).toLocaleDateString(i18n.language, { month: "long", year: "numeric" });
  return (
    <>
      <article className="flex flex-col gap-4 px-4 py-6">
      <div className="flex items-start justify-between gap-3">
        <Avatar name={name} size="lg" />
        {member && viewer && (
          <div className="flex items-center gap-1">
            {!viewer.blocked && (
              <MorphButton
                className={`sc-btn sc-btn-sm ${viewer.following ? "sc-btn-quiet" : "sc-btn-outline"}`}
                type="button"
                label={viewer.following ? t("profile.following") : t("profile.follow")}
                aria-pressed={viewer.following}
                // Not disabled while it saves, which would dim it mid-change: a tap while saving does nothing.
                onClick={() => relation.isPending || relation.mutate({ path: "follow", on: !viewer.following })}
                data-cursor="link"
              />
            )}
            <Menu label={t("profile.more")} items={menu} />
          </div>
        )}
        {own && (
          <div className="flex flex-wrap justify-end gap-2">
            <Link className="sc-btn sc-btn-outline sc-btn-sm" to="/profile/edit" data-cursor="link">
              {t("profile.edit")}
            </Link>
            <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/account" data-cursor="link">
              {t("account.title")}
            </Link>
            <button
              className="sc-btn sc-btn-quiet sc-btn-sm"
              type="button"
              disabled={signOut.isPending}
              onClick={() => signOut.mutate()}
              data-cursor="link"
            >
              {t("profile.signOut")}
            </button>
          </div>
        )}
      </div>
      <div>
        <PageTitle className="break-words">{name}</PageTitle>
        <p className="text-meta text-ink-muted">@{p.username}</p>
      </div>
      <FormError error={signOut.error ?? relation.error} />
      {p.bio && <p className="text-body whitespace-pre-line break-words">{p.bio}</p>}
      <div className="flex flex-wrap gap-2">
        {p.institution && <span className="sc-chip sc-chip-outline">{p.institution}</span>}
        {p.interests.map((interest) => (
          <span key={interest.slug} className="sc-chip sc-chip-outline">
            {interest.name}
          </span>
        ))}
      </div>
      <p className="text-meta text-ink-muted">
        {t("profile.followers", { count: p.follower_count })} · {t("profile.followingCount", { count: p.following_count })} ·{" "}
        {t("profile.reputation", { count: p.reputation })} ·{" "}
        {t("profile.joined", { date: joined })}
      </p>
      </article>
      {viewer?.blocked ? (
        <div className="px-4">
          <Notice>{t("profile.blockedNotice", { username: p.username })}</Notice>
        </div>
      ) : (
        <section aria-label={t("profile.posts")} className="border-t border-line">
          <PostList queryKey={["profile-posts", p.username]} path={`/profiles/${p.username}/posts`} empty={t("profile.noPosts")} />
        </section>
      )}
      <AnimatePresence>
        {dialog === "block" && (
          <ConfirmDialog
            key="block"
            title={t("profile.blockTitle", { username: p.username })}
            body={t("profile.blockBody")}
            confirm={t("profile.blockConfirm")}
            cancel={t("common.cancel")}
            danger
            pending={relation.isPending}
            onConfirm={() => relation.mutate({ path: "block", on: true })}
            onClose={() => setDialog(null)}
          />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {dialog === "report" && <ReportDialog key="report" target={{ target_type: "user", username: p.username }} onClose={() => setDialog(null)} />}
      </AnimatePresence>
    </>
  );
}

/** /profile: your own profile, or the next step to get one. */
export function MyProfileRedirect() {
  const { data: session, isPending } = useSession();
  if (isPending) return null;
  if (!session) return <Navigate to="/sign-in" replace />;
  if (!session.profile) return <Navigate to="/welcome" replace />;
  return <Navigate to={`/u/${session.profile.username}`} replace />;
}
