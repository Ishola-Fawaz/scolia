import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Shield } from "lucide-react";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useEffect, useState } from "react";
import { Trans, useTranslation } from "react-i18next";
import { Link, Navigate } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { Avatar } from "../../components/ui/Avatar";
import { CheckField, FormError } from "../../components/ui/form";
import { Tabs } from "../../components/ui/Tabs";
import { api } from "../../lib/api";
import { useArrive, useArriving } from "../../lib/motion";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { MODERATION_KINDS, type Notification, type NotificationPage, type Preferences } from "./types";
import { statusKey } from "./useHasNew";

const TABS = ["activity", "settings"] as const;
type Tab = (typeof TABS)[number];

export function NotificationsPage() {
  const { t } = useTranslation();
  const { data: session, isPending } = useSession();
  const [tab, setTab] = useState<Tab>("activity");
  if (isPending) return null;
  if (!session) return <Navigate to="/sign-in" replace />;
  if (!session.profile) return <Navigate to="/welcome" replace />;
  return (
    <div>
      <div className="flex flex-col gap-3 border-b border-line px-4 py-4">
        <div>
          <PageTitle>{t("nav.notifications")}</PageTitle>
          <p className="text-meta mt-1 text-ink-muted">{t("notifications.intro")}</p>
        </div>
        <Tabs tabs={TABS} value={tab} onChange={setTab} label={t("notifications.tabs.label")} render={(name) => t(`notifications.tabs.${name}`)} />
      </div>
      <div role="tabpanel">{tab === "activity" ? <Activity userId={session.user.id} /> : <Settings />}</div>
    </div>
  );
}

function Activity({ userId }: { userId: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const list = useInfiniteQuery({
    queryKey: ["notifications", "list", userId],
    queryFn: ({ pageParam }) =>
      api<NotificationPage>(pageParam ? `/notifications?cursor=${encodeURIComponent(pageParam)}` : "/notifications"),
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    staleTime: 0,
  });
  const items = list.data?.pages.flatMap((page) => page.items.map((item, index) => ({ ...item, index }))) ?? [];
  const arriving = useArriving(list.dataUpdatedAt);
  const newest = items[0]?.created_at;
  const unread = items.some((item) => !item.read);

  // Seeing the list reads it. Items keep their "new" mark until the next visit, and
  // anything that arrives after the list loaded stays new.
  const markRead = useMutation({
    mutationFn: (upTo: string) => api("/notifications/read", { method: "POST", body: { up_to: upTo } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: statusKey(userId) }),
  });
  const { mutate } = markRead;
  useEffect(() => {
    if (newest && unread) mutate(newest);
  }, [newest, unread, mutate]);

  if (list.isPending) return <ListSkeleton />;
  if (list.isError) {
    return (
      <div className="flex flex-col items-start gap-3 p-4">
        <FormError error={list.error} />
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => void list.refetch()}>
          {t("common.retry")}
        </button>
      </div>
    );
  }
  if (!items.length) return <p className="text-body px-4 py-8 text-ink-muted">{t("notifications.empty")}</p>;
  return (
    <>
      <ul className="relative">
        <AnimatePresence initial={arriving} mode="popLayout">
          {items.map((item) => (
            <NotificationItem key={item.id} item={item} index={item.index} />
          ))}
        </AnimatePresence>
      </ul>
      {list.hasNextPage && (
        <div className="flex justify-center p-4">
          <button
            className="sc-btn sc-btn-quiet sc-btn-sm"
            type="button"
            disabled={list.isFetchingNextPage}
            onClick={() => void list.fetchNextPage()}
          >
            {list.isFetchingNextPage ? t("common.loading") : t("feed.more")}
          </button>
        </div>
      )}
    </>
  );
}

/** Where each kind of notification leads: the reply, the answer, the new follower, or a
 * moderator's decision. */
export function notificationLink(item: Notification): string {
  if (MODERATION_KINDS.includes(item.kind)) return `/decisions/${item.action_id}`;
  if (item.kind === "follow") return `/u/${item.actor?.username}`;
  if (item.question_id) return `/q/${item.question_id}${item.answer_id ? `#answer-${item.answer_id}` : ""}`;
  return `/p/${item.post_id}${item.comment_id ? `#comment-${item.comment_id}` : ""}`;
}

function NotificationItem({ item, index }: { item: Notification; index: number }) {
  const arrive = useArrive();
  const { t, i18n } = useTranslation();
  // Moderators aren't named to the people they act on.
  const name = item.actor ? (item.actor.display_name ?? item.actor.username) : "";
  const what = t(`notifications.target.${item.target_type ?? "post"}`);
  return (
    <m.li className="border-b border-line" {...arrive(index)}>
      <Link to={notificationLink(item)} className="flex gap-3 px-4 py-3 hover:bg-hover" data-cursor="link">
        {item.actor ? (
          <Avatar name={name} size="sm" />
        ) : (
          <span className="sc-avatar sc-avatar-sm" aria-hidden>
            <Shield className="sc-icon" />
          </span>
        )}
        <div className="min-w-0 flex-1">
          <p className="text-body">
            <Trans
              i18nKey={`notifications.kind.${item.kind}`}
              values={{ name, what }}
              components={{ strong: <strong className="font-semibold" /> }}
            />
            <span className="text-meta text-ink-muted">
              {" · "}
              <time dateTime={item.created_at}>{shortTime(item.created_at, Date.now(), i18n.language)}</time>
            </span>
          </p>
          {item.excerpt && <p className="text-meta mt-1 line-clamp-2 text-ink-muted">{item.excerpt}</p>}
        </div>
        {!item.read && (
          <span className="mt-2 flex shrink-0">
            <span className="block h-[7px] w-[7px] rounded-full bg-ink" aria-hidden />
            <span className="sr-only">{t("notifications.new")}</span>
          </span>
        )}
      </Link>
    </m.li>
  );
}

const KINDS = ["replies", "answers", "accepted", "follows"] as const;

function Settings() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const key = ["notifications", "preferences"];
  const preferences = useQuery({ queryKey: key, queryFn: () => api<Preferences>("/notifications/preferences") });
  const save = useMutation({
    mutationFn: (next: Preferences) => api<Preferences>("/notifications/preferences", { method: "PUT", body: next }),
    onMutate: (next) => {
      const before = queryClient.getQueryData<Preferences>(key);
      queryClient.setQueryData(key, next);
      return before;
    },
    onError: (_error, _next, before) => queryClient.setQueryData(key, before),
    onSuccess: (saved) => queryClient.setQueryData(key, saved),
  });

  if (preferences.isPending) return <ListSkeleton />;
  if (preferences.isError) {
    return (
      <div className="p-4">
        <FormError error={preferences.error} />
      </div>
    );
  }
  const current = preferences.data;
  return (
    <section aria-labelledby="notification-settings" className="flex flex-col gap-3 px-4 py-5">
      <div>
        <h2 id="notification-settings" className="text-body-strong">
          {t("notifications.settings.title")}
        </h2>
        <p className="text-meta mt-1 text-ink-muted">{t("notifications.settings.hint")}</p>
      </div>
      <fieldset className="flex flex-col gap-2" aria-labelledby="notification-settings">
        {KINDS.map((kind) => (
          <CheckField
            key={kind}
            label={t(`notifications.settings.${kind}`)}
            checked={current[kind]}
            onChange={(event) => save.mutate({ ...current, [kind]: event.target.checked })}
          />
        ))}
      </fieldset>
      <p className="text-meta text-ink-muted" role="status">
        {save.isSuccess ? t("notifications.settings.saved") : ""}
      </p>
      {save.isError && <FormError error={save.error} />}
    </section>
  );
}

function ListSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading">
      {[0, 1, 2].map((i) => (
        <div key={i} className="flex gap-3 border-b border-line px-4 py-3">
          <div className="sc-skel h-8 w-8 shrink-0" />
          <div className="flex flex-1 flex-col gap-2">
            <div className="sc-skel w-1/2" />
            <div className="sc-skel w-2/3" />
          </div>
        </div>
      ))}
    </div>
  );
}
