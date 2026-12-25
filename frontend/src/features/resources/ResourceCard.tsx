import { AlertCircle, Check, FileText, Image as ImageIcon, Loader } from "lucide-react";
import * as m from "motion/react-m";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useArrive } from "../../lib/motion";
import { formatSize, kindLabel, type Resource, type ResourceFile } from "./types";

/**
 * Where a file is in its checks. Green only for a real virus scan (DESIGN_SYSTEM.md): files
 * with Scolia's own checks only say so plainly.
 */
export function ScanStatus({ file }: { file: ResourceFile }) {
  const { t } = useTranslation();
  if (file.status === "checking") {
    return (
      <span className="inline-flex items-center gap-1 font-sans">
        <Loader className="sc-icon size-3.5" aria-hidden />
        {t("resource.status.checking")}
      </span>
    );
  }
  if (file.status !== "available") {
    return (
      <span className="inline-flex items-center gap-1 font-sans text-danger">
        <AlertCircle className="sc-icon size-3.5" aria-hidden />
        {t("resource.status.unavailable")}
      </span>
    );
  }
  if (file.virus_scanned) {
    return (
      <span className="sc-scan">
        <Check className="sc-icon" aria-hidden />
        {t("resource.status.scanned")}
      </span>
    );
  }
  return <span className="font-sans">{t("resource.status.notScanned")}</span>;
}

export function FileMeta({ file }: { file: ResourceFile }) {
  const { t, i18n } = useTranslation();
  const pages = file.pages ? t(`resource.pages.${file.kind === "pptx" ? "slides" : file.kind === "xlsx" ? "sheets" : "pages"}`, { count: file.pages }) : null;
  return (
    <span className="sc-resource-meta">
      <span>{formatSize(file.size, i18n.language)}</span>
      {pages && (
        <>
          <span aria-hidden="true">·</span>
          <span>{pages}</span>
        </>
      )}
      {file.width && file.height && (
        <>
          <span aria-hidden="true">·</span>
          <span>
            {file.width} × {file.height}
          </span>
        </>
      )}
      <span aria-hidden="true">·</span>
      <ScanStatus file={file} />
    </span>
  );
}

export function FileTile({ file }: { file: ResourceFile }) {
  const Icon = file.kind === "png" || file.kind === "jpeg" ? ImageIcon : FileText;
  return (
    <span className="sc-resource-type" aria-hidden="true">
      <Icon className="sc-icon" />
      {kindLabel(file)}
    </span>
  );
}

/** A resource in a list: the file's tile, its title, and what it is. */
export function ResourceRow({ resource: r, index = 0 }: { resource: Resource; index?: number }) {
  const { t } = useTranslation();
  const arrive = useArrive();
  return (
    <m.li className="border-b border-line px-4 py-3" {...arrive(index)}>
      <Link to={`/r/${r.id}`} className="sc-resource mt-0 max-w-none hover:bg-hover" data-cursor="label" data-cursor-label={t("resource.open")}>
        <FileTile file={r.file} />
        <span className="sc-resource-main">
          <span className="sc-resource-title block">{r.title}</span>
          <span className="text-meta block truncate text-ink-muted">
            {t(`resource.categories.${r.category}`)}
            {r.community && ` · ${r.community.name}`}
          </span>
          <FileMeta file={r.file} />
        </span>
      </Link>
    </m.li>
  );
}
