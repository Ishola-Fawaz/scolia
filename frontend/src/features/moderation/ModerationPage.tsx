import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence } from "motion/react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError, Notice } from "../../components/ui/form";
import { Tabs } from "../../components/ui/Tabs";
import { api } from "../../lib/api";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { CopyrightNotices } from "../copyright/CopyrightNotices";
import { NoteDialog } from "./NoteDialog";
import { LOG_ACTIONS, type AppealQueueItem, type LogPage, type Report } from "./types";

// Copyright notices are handled by admins, separately from moderation (ARCHITECTURE.md 10.3).
const TABS = ["reports", "appeals", "log", "copyright"] as const;
const MODERATOR_TABS = TABS.filter((name) => name !== "copyright");
type Tab = (typeof TABS)[number];

/** Scolia's moderators: open reports, appeals against decisions, and the log of every decision. */
export function ModerationPage() {
  const { t } = useTranslation();
  const { data: session, isPending } = useSession();
  const [params, setParams] = useSearchParams();
  const admin = session?.user.role === "admin";
  const tabs = admin ? TABS : MODERATOR_TABS;
  const tab: Tab = tabs.find((name) => name === params.get("tab")) ?? "reports";
  const moderator = session?.user.role === "moderator" || admin;
  if (isPending) return null;
  if (!moderator) return <Navigate to="/" replace />;

  return (
    <div>
      <div className="flex flex-col gap-3 border-b border-line px-4 py-4">
        <div>
          <PageTitle>{t("nav.moderation")}</PageTitle>
          <p className="text-meta mt-1 text-ink-muted">{t(`moderation.intro.${tab}`)}</p>
        </div>
        <Tabs
          tabs={tabs}
          value={tab}
          label={t("moderation.tabsLabel")}
          render={(name) => t(`moderation.tabs.${name}`)}
          onChange={(name) => setParams(name === "reports" ? {} : { tab: name }, { replace: true })}
        />
      </div>
      <div role="tabpanel">
        {tab === "reports" ? <Reports /> : tab === "appeals" ? <Appeals admin={admin} /> : tab === "copyright" ? <CopyrightNotices /> : <Log />}
      </div>
    </div>
  );
}

function Empty({ children }: { children: string }) {
  return <p className="text-body px-4 py-8 text-ink-muted">{children}</p>;
}

function Reports() {
  const { t } = useTranslation();
  const reports = useQuery({ queryKey: ["moderation"], queryFn: () => api<Report[]>("/moderation/reports") });
  if (reports.isPending) return <div className="sc-skel m-4 w-2/3" />;
  if (reports.isError) {
    return (
      <div className="p-4">
        <FormError error={reports.error} />
      </div>
    );
  }
  if (!reports.data.length) return <Empty>{t("moderation.empty.reports")}</Empty>;
  return (
    <ul>
      {reports.data.map((report) => (
        <ReportRow key={report.id} report={report} />
      ))}
    </ul>
  );
}

type Action = "remove" | "suspend" | "close" | "dismiss";

function ReportRow({ report }: { report: Report }) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState<Action | null>(null);
  const resolve = (action: Action, note: string | null = null) =>
    api(`/moderation/reports/${report.id}/resolve`, { method: "POST", body: { action, note } }).then(() =>
      queryClient.invalidateQueries({ queryKey: ["moderation"] }),
    );
  // Someone under 16 can't hold an account: it's closed and erased, not suspended.
  const strong: Action = report.target_type !== "user" ? "remove" : report.reason === "underage" ? "close" : "suspend";
  return (
    <li className="flex flex-col gap-2 border-b border-line p-4">
      <p className="text-meta text-ink-muted">
        {t(`moderation.target.${report.target_type}`)} · {t(`report.reasons.${report.reason}`)} · @{report.reporter} ·{" "}
        {shortTime(report.created_at, Date.now(), i18n.language)}
        {report.open_reports_on_target > 1 && ` · ${t("moderation.count", { count: report.open_reports_on_target })}`}
      </p>
      {report.target_author && (
        <p className="text-body-strong">
          <Link to={`/u/${report.target_author}`} className="hover:underline">
            @{report.target_author}
          </Link>
        </p>
      )}
      {report.target_excerpt && <blockquote className="text-body rounded-md bg-surface-sunken px-3 py-2 whitespace-pre-line">{report.target_excerpt}</blockquote>}
      {report.details && <p className="text-body text-ink-muted">“{report.details}”</p>}
      {report.question_id && (
        <Link className="text-meta underline" to={`/q/${report.question_id}`}>
          {t("moderation.view")}
        </Link>
      )}
      {report.post_id && (
        <Link className="text-meta underline" to={`/p/${report.post_id}`}>
          {t("moderation.view")}
        </Link>
      )}
      {report.resource_id && (
        <Link className="text-meta underline" to={`/r/${report.resource_id}`}>
          {t("moderation.view")}
        </Link>
      )}
      <div className="flex gap-2">
        <button className="sc-btn sc-btn-outline sc-btn-sm" type="button" onClick={() => setConfirming(strong)}>
          {t(`moderation.actions.${strong}`)}
        </button>
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setConfirming("dismiss")}>
          {t("moderation.actions.dismiss")}
        </button>
      </div>
      <AnimatePresence>
        {confirming && (
          <NoteDialog
            key="confirm"
            title={t(`moderation.confirm.${confirming}`)}
            body={t(`moderation.confirmBody.${confirming}`)}
            confirm={t(`moderation.actions.${confirming}`)}
            danger={confirming !== "dismiss"}
            onConfirm={(note) => resolve(confirming, note)}
            onClose={() => setConfirming(null)}
          />
        )}
      </AnimatePresence>
    </li>
  );
}

function Appeals({ admin }: { admin: boolean }) {
  const { t } = useTranslation();
  const appeals = useQuery({ queryKey: ["moderation", "appeals"], queryFn: () => api<AppealQueueItem[]>("/moderation/appeals") });
  if (appeals.isPending) return <div className="sc-skel m-4 w-2/3" />;
  if (appeals.isError) {
    return (
      <div className="p-4">
        <FormError error={appeals.error} />
      </div>
    );
  }
  if (!appeals.data.length) return <Empty>{t("moderation.empty.appeals")}</Empty>;
  return (
    <ul>
      {appeals.data.map((item) => (
        <AppealRow key={item.id} item={item} admin={admin} />
      ))}
    </ul>
  );
}

function AppealRow({ item, admin }: { item: AppealQueueItem; admin: boolean }) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const [deciding, setDeciding] = useState<"upheld" | "overturned" | null>(null);
  const d = item.decision;
  const decide = (outcome: "upheld" | "overturned", note: string | null) =>
    api(`/moderation/appeals/${item.id}/decide`, { method: "POST", body: { outcome, note } }).then(() =>
      queryClient.invalidateQueries({ queryKey: ["moderation"] }),
    );
  // Someone else reviews an appeal; an admin may review their own decision only when no one
  // else can, which the server checks.
  const blocked = item.own_decision && !admin;
  return (
    <li className="flex flex-col gap-2 border-b border-line p-4">
      <p className="text-meta text-ink-muted">
        {t(`moderation.target.${d.target_type}`)} · {t(`moderation.log.action.${d.action}`)}
        {item.decided_by && ` · @${item.decided_by}`}
        {d.community && ` · ${d.community}`} · {shortTime(d.created_at, Date.now(), i18n.language)}
      </p>
      {d.excerpt && <blockquote className="text-body rounded-md bg-surface-sunken px-3 py-2 whitespace-pre-line">{d.excerpt}</blockquote>}
      {d.note && (
        <p className="text-body">
          <span className="text-ink-muted">{t("moderation.noteLabel")}</span> {d.note}
        </p>
      )}
      <p className="text-body">
        <span className="text-body-strong">{item.appellant ? `@${item.appellant}` : t("common.deletedAccount")}</span>{" "}
        <span className="text-ink-muted">{t("moderation.appeals.says")}</span>
      </p>
      <p className="text-body whitespace-pre-line">“{item.reason}”</p>
      {item.own_decision && <Notice>{t("moderation.appeals.own")}</Notice>}
      <div className="flex gap-2">
        <button className="sc-btn sc-btn-outline sc-btn-sm" type="button" disabled={blocked} onClick={() => setDeciding("overturned")}>
          {t("moderation.appeals.overturn")}
        </button>
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled={blocked} onClick={() => setDeciding("upheld")}>
          {t("moderation.appeals.uphold")}
        </button>
      </div>
      <AnimatePresence>
        {deciding && (
          <NoteDialog
            key="decide"
            title={t(`moderation.appeals.confirm.${deciding}`)}
            body={t(`moderation.appeals.confirmBody.${deciding}`)}
            confirm={t(deciding === "overturned" ? "moderation.appeals.overturn" : "moderation.appeals.uphold")}
            danger={false}
            onConfirm={(note) => decide(deciding, note)}
            onClose={() => setDeciding(null)}
          />
        )}
      </AnimatePresence>
    </li>
  );
}

function Log() {
  const { t, i18n } = useTranslation();
  const [action, setAction] = useState("");
  const log = useInfiniteQuery({
    queryKey: ["moderation", "log", action],
    queryFn: ({ pageParam }) => {
      const query = new URLSearchParams();
      if (pageParam) query.set("cursor", pageParam);
      if (action) query.set("action", action);
      const search = query.toString();
      return api<LogPage>(`/moderation/log${search ? `?${search}` : ""}`);
    },
    initialPageParam: "",
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
  const entries = log.data?.pages.flatMap((page) => page.items) ?? [];
  return (
    <>
      <div className="flex items-center gap-2 border-b border-line px-4 py-3">
        <label className="text-label" htmlFor="log-action">
          {t("moderation.log.filter")}
        </label>
        <select id="log-action" className="sc-input w-auto" value={action} onChange={(event) => setAction(event.target.value)}>
          <option value="">{t("moderation.log.all")}</option>
          {LOG_ACTIONS.map((name) => (
            <option key={name} value={name}>
              {t(`moderation.log.action.${name}`)}
            </option>
          ))}
        </select>
      </div>
      {log.isPending && <div className="sc-skel m-4 w-2/3" />}
      {log.isError && (
        <div className="p-4">
          <FormError error={log.error} />
        </div>
      )}
      {log.isSuccess && !entries.length && <Empty>{t("moderation.empty.log")}</Empty>}
      <ul>
        {entries.map((entry) => (
          <li key={entry.id} className="flex flex-col gap-1 border-b border-line px-4 py-3">
            <p className="text-body">
              <span className="text-body-strong">{t(`moderation.log.action.${entry.action}`)}</span> ·{" "}
              {t(`moderation.target.${entry.target_type}`)}
              {entry.community && ` · ${entry.community}`}
            </p>
            <p className="text-meta text-ink-muted">
              {entry.moderator ? `@${entry.moderator}` : t("moderation.log.formerModerator")} ·{" "}
              <time dateTime={entry.created_at} title={new Date(entry.created_at).toLocaleString(i18n.language)}>
                {shortTime(entry.created_at, Date.now(), i18n.language)}
              </time>
              {entry.report_reason && ` · ${t("moderation.log.reported", { reason: t(`report.reasons.${entry.report_reason}`) })}`}
            </p>
            {entry.target_summary && <p className="text-meta line-clamp-2 text-ink-muted">{entry.target_summary}</p>}
            {entry.note && (
              <p className="text-meta">
                <span className="text-ink-muted">{t("moderation.noteLabel")}</span> {entry.note}
              </p>
            )}
            {entry.appeal && <p className="text-meta">{t(`moderation.log.appeal.${entry.appeal.status}`)}</p>}
          </li>
        ))}
      </ul>
      {log.hasNextPage && (
        <div className="flex justify-center p-4">
          <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled={log.isFetchingNextPage} onClick={() => void log.fetchNextPage()}>
            {log.isFetchingNextPage ? t("common.loading") : t("feed.more")}
          </button>
        </div>
      )}
    </>
  );
}
