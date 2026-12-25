import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { AnimatePresence } from "motion/react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { FormError, Notice } from "../../components/ui/form";
import { Menu, type MenuItem } from "../../components/ui/Menu";
import { ConfirmDialog } from "../../components/ui/Modal";
import { api, ApiError } from "../../lib/api";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { RemoveDialog } from "../moderation/NoteDialog";
import { ReportDialog } from "../moderation/ReportDialog";
import { AuthorName } from "../posts/Author";
import { PostSkeleton } from "../posts/PostList";
import { FileMeta, FileTile } from "./ResourceCard";
import type { Resource } from "./types";

const CHECKING_POLL_MS = 3000;

export function ResourcePage() {
  const { t, i18n } = useTranslation();
  const { resourceId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const key = ["resource", resourceId];
  const resource = useQuery({
    queryKey: key,
    queryFn: () => api<Resource>(`/resources/${resourceId}`),
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 1,
    // A file being checked is looked at again every few seconds, until it's done.
    refetchInterval: (query) => (query.state.data?.file.status === "checking" ? CHECKING_POLL_MS : false),
  });
  const [confirming, setConfirming] = useState(false);
  const [reporting, setReporting] = useState(false);
  const [moderating, setModerating] = useState(false);
  const remove = useMutation({
    mutationFn: () => api(`/resources/${resourceId}`, { method: "DELETE" }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["resources"] });
      void queryClient.invalidateQueries({ queryKey: ["library", "storage"] });
      navigate("/library?tab=mine");
    },
  });

  if (resource.isPending) return <PostSkeleton />;
  if (resource.isError) {
    const missing = resource.error instanceof ApiError && resource.error.status === 404;
    return (
      <div className="flex flex-col items-start gap-3 px-4 py-6">
        {missing ? (
          <>
            <h1 className="text-title">{t("resource.missingTitle")}</h1>
            <p className="text-body text-ink-muted">{t("resource.missingBody")}</p>
          </>
        ) : (
          <FormError error={resource.error} />
        )}
        <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/library">
          {t("library.title")}
        </Link>
      </div>
    );
  }

  const r = resource.data;
  const file = r.file;
  const signedIn = Boolean(session?.profile);
  const removed = r.status === "removed";
  const items: MenuItem[] = r.viewer.own
    ? removed
      ? []
      : [{ label: t("resource.delete"), onSelect: () => setConfirming(true), danger: true }]
    : signedIn
      ? [
          { label: t("resource.report"), onSelect: () => setReporting(true) },
          ...(r.viewer.moderate && r.community ? [{ label: t("moderation.remove.action"), onSelect: () => setModerating(true), danger: true }] : []),
        ]
      : [];
  const image = file.kind === "png" || file.kind === "jpeg";
  return (
    <article className="flex flex-col gap-4 px-4 py-6" aria-labelledby="resource-title">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <PageTitle id="resource-title">{r.title}</PageTitle>
          <p className="text-meta mt-1 text-ink-muted">
            {t(`resource.categories.${r.category}`)}
            {r.community && (
              <>
                {" · "}
                <Link className="sc-post-community hover:underline" to={`/c/${r.community.slug}`}>
                  {r.community.name}
                </Link>
              </>
            )}
            {" · "}
            <AuthorName author={r.author} /> · {shortTime(r.created_at, Date.now(), i18n.language)}
            {r.download_count > 0 && ` · ${t("resource.downloads", { count: r.download_count })}`}
          </p>
        </div>
        {items.length > 0 && <Menu label={t("resource.moreOptions")} items={items} />}
      </div>

      {removed && <Notice>{t("resource.removed")}</Notice>}
      {file.status === "checking" && <Notice>{t("resource.checking")}</Notice>}
      {file.problem && (
        <div className="sc-error" role="alert">
          <span>{file.problem}</span>
        </div>
      )}

      <div className="sc-resource mt-0 max-w-none">
        <FileTile file={file} />
        <div className="sc-resource-main">
          <div className="sc-resource-title">{file.name}</div>
          <FileMeta file={file} />
        </div>
        {r.viewer.can_download ? (
          <a className="sc-btn sc-btn-quiet sc-btn-sm" href={`/api/v1/resources/${r.id}/download`} download data-cursor="link">
            <Download className="sc-icon" aria-hidden />
            {t("resource.download")}
          </a>
        ) : (
          !signedIn &&
          file.status === "available" && (
            <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/sign-in">
              {t("resource.signInToDownload")}
            </Link>
          )
        )}
      </div>
      {file.status === "available" && !file.virus_scanned && <p className="text-meta text-ink-muted">{t("resource.notScannedHint")}</p>}

      {image && r.viewer.can_download ? (
        <img
          className="max-h-[70vh] w-auto max-w-full self-start rounded-md border border-line"
          src={`/api/v1/resources/${r.id}/preview`}
          alt={t("resource.imageAlt", { title: r.title })}
          width={file.width ?? undefined}
          height={file.height ?? undefined}
          loading="lazy"
        />
      ) : (
        file.excerpt && (
          <section aria-labelledby="resource-preview" className="flex flex-col gap-2">
            <h2 id="resource-preview" className="text-body-strong">
              {t("resource.preview")}
            </h2>
            <p className="text-body max-h-72 overflow-hidden rounded-md bg-surface-sunken px-4 py-3 whitespace-pre-line">{file.excerpt}</p>
          </section>
        )
      )}

      {r.body_html && <div className="sc-prose" dangerouslySetInnerHTML={{ __html: r.body_html }} />}

      <p className="text-meta text-ink-muted">
        {t("resource.copyrightPrompt")}{" "}
        <Link className="underline" to={`/copyright?resource=${r.id}`}>
          {t("resource.copyrightLink")}
        </Link>
      </p>
      <FormError error={remove.error} />

      <AnimatePresence>
        {confirming && (
          <ConfirmDialog
            key="delete"
            title={t("resource.deleteTitle")}
            body={t("resource.deleteBody")}
            confirm={t("resource.delete")}
            cancel={t("common.cancel")}
            danger
            pending={remove.isPending}
            onConfirm={() => remove.mutate(undefined, { onSettled: () => setConfirming(false) })}
            onClose={() => setConfirming(false)}
          />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {reporting && <ReportDialog key="report" target={{ target_type: "resource", target_id: r.id }} onClose={() => setReporting(false)} />}
      </AnimatePresence>
      <AnimatePresence>
        {moderating && r.community && (
          <RemoveDialog
            key="moderate"
            community={r.community.slug}
            target={{ target_type: "resource", target_id: r.id }}
            onRemoved={() => {
              void queryClient.invalidateQueries({ queryKey: ["resources"] });
              navigate("/library");
            }}
            onClose={() => setModerating(false)}
          />
        )}
      </AnimatePresence>
    </article>
  );
}
