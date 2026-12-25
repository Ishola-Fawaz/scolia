import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Upload as UploadIcon } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useNavigate, useSearchParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { CheckField, FormError, Notice, TextArea, TextField, fieldErrors } from "../../components/ui/form";
import { api, ApiError, uploadFile } from "../../lib/api";
import { useSession } from "../auth/session";
import type { Community } from "../communities/types";
import { ACCEPT, BODY_MAX, CATEGORIES, TITLE_MAX, TITLE_MIN, formatSize, type Category, type Resource, type StorageInfo, type Upload } from "./types";

type Sending = { state: "idle" } | { state: "sending"; progress: number } | { state: "sent"; upload: Upload } | { state: "failed"; error: unknown };

/**
 * Share a file. It starts uploading as soon as it's chosen, while the rest of the form is
 * filled in; the server checks it once the resource is created.
 */
export function UploadPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [params] = useSearchParams();
  const { data: session, isPending } = useSession();
  const [file, setFile] = useState<File | null>(null);
  const [sending, setSending] = useState<Sending>({ state: "idle" });
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [category, setCategory] = useState<Category | "">("");
  const [community, setCommunity] = useState(params.get("community") ?? "");
  const [rights, setRights] = useState(false);
  const abort = useRef<(() => void) | null>(null);
  useEffect(() => () => abort.current?.(), []);

  const storage = useQuery({ queryKey: ["library", "storage"], queryFn: () => api<StorageInfo>("/library/storage") });
  const joined = useQuery({
    queryKey: ["communities", "mine", ""],
    queryFn: () => api<Community[]>("/communities?mine=true"),
    enabled: Boolean(session?.profile),
  });
  const share = useMutation({
    mutationFn: () =>
      api<Resource>("/resources", {
        method: "POST",
        body: {
          file_id: sending.state === "sent" ? sending.upload.id : null,
          title,
          body,
          category,
          community: community || null,
          rights_confirmed: rights,
        },
      }),
    onSuccess: (resource) => {
      void queryClient.invalidateQueries({ queryKey: ["resources"] });
      void queryClient.invalidateQueries({ queryKey: ["library", "storage"] });
      navigate(`/r/${resource.id}`);
    },
  });

  if (isPending) return null;
  if (!session?.profile) return <Navigate to="/sign-in" replace />;

  const choose = (chosen: File | null) => {
    abort.current?.();
    setFile(chosen);
    share.reset();
    if (!chosen) {
      setSending({ state: "idle" });
      return;
    }
    if (!title) setTitle(chosen.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").slice(0, TITLE_MAX));
    const limits = storage.data;
    if (limits && chosen.size > limits.max_file) {
      setSending({ state: "failed", error: new ApiError(413, "file_too_big", t("upload.tooBig", { size: formatSize(limits.max_file, i18n.language) })) });
      return;
    }
    setSending({ state: "sending", progress: 0 });
    const request = uploadFile<Upload>("/uploads", chosen, (progress) => setSending({ state: "sending", progress }));
    abort.current = request.abort;
    request.done.then(
      (upload) => setSending({ state: "sent", upload }),
      (error: unknown) => {
        if (!(error instanceof ApiError && error.code === "aborted")) setSending({ state: "failed", error });
      },
    );
  };

  const errors = fieldErrors(share.error);
  const ready = sending.state === "sent" && title.trim().length >= TITLE_MIN && category && rights && !share.isPending;
  const limits = storage.data;
  if (limits && !limits.enabled) {
    return (
      <div className="flex max-w-2xl flex-col gap-4 px-4 py-6">
        <PageTitle>{t("upload.title")}</PageTitle>
        <Notice>{t("upload.off")}</Notice>
      </div>
    );
  }
  return (
    <form
      className="flex max-w-2xl flex-col gap-5 px-4 py-6"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        if (ready) share.mutate();
      }}
    >
      <div>
        <PageTitle>{t("upload.title")}</PageTitle>
        <p className="text-body mt-1 text-ink-muted">{t("upload.intro")}</p>
      </div>
      <p className="text-body rounded-md bg-surface-sunken px-4 py-3">{t("upload.rules")}</p>

      <div className="flex flex-col gap-2">
        <label htmlFor="upload-file" className="text-label">
          {t("upload.file")}
        </label>
        <label className="sc-btn sc-btn-outline self-start" htmlFor="upload-file" data-cursor="link">
          <UploadIcon className="sc-icon" aria-hidden />
          {file ? t("upload.another") : t("upload.choose")}
        </label>
        <input
          id="upload-file"
          className="sr-only"
          type="file"
          accept={ACCEPT}
          aria-describedby="upload-file-hint"
          onChange={(event) => choose(event.target.files?.[0] ?? null)}
        />
        <p id="upload-file-hint" className="text-meta text-ink-muted">
          {t("upload.fileHint", {
            size: limits ? formatSize(limits.max_file, i18n.language) : "25 MB",
          })}
          {limits && ` ${t("upload.used", { used: formatSize(limits.used, i18n.language), quota: formatSize(limits.quota, i18n.language) })}`}
        </p>
        {file && (
          <div className="text-body flex flex-col gap-1" aria-live="polite">
            <span className="font-mono text-meta">
              {file.name} · {formatSize(file.size, i18n.language)}
            </span>
            {sending.state === "sending" && (
              <>
                <progress className="sc-progress" value={sending.progress} max={1} aria-label={t("upload.progress")} />
                <span className="text-meta text-ink-muted">{t("upload.sending", { percent: Math.round(sending.progress * 100) })}</span>
              </>
            )}
            {sending.state === "sent" && <span className="text-meta text-ink-muted">{t("upload.sent")}</span>}
            {sending.state === "failed" && <FormError error={sending.error} />}
          </div>
        )}
        <p className="text-meta text-ink-muted">{t("upload.privacy")}</p>
      </div>

      {!Object.keys(errors).length && <FormError error={share.error} />}
      <TextField
        label={t("upload.titleLabel")}
        value={title}
        maxLength={TITLE_MAX}
        required
        onChange={(event) => setTitle(event.target.value)}
        error={errors.title}
      />
      <TextArea
        label={t("upload.description")}
        hint={t("upload.descriptionHint")}
        value={body}
        rows={4}
        maxLength={BODY_MAX}
        onChange={(event) => setBody(event.target.value)}
        error={errors.body}
      />
      <div className="flex flex-col gap-1.5">
        <label className="text-label" htmlFor="upload-category">
          {t("upload.category")}
        </label>
        <select id="upload-category" className="sc-input" value={category} required onChange={(event) => setCategory(event.target.value as Category)}>
          <option value="" disabled>
            {t("upload.chooseCategory")}
          </option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {t(`resource.categories.${c}`)}
            </option>
          ))}
        </select>
      </div>
      <div className="flex flex-col gap-1.5">
        <label className="text-label" htmlFor="upload-community">
          {t("questions.form.community")}
        </label>
        <select id="upload-community" className="sc-input" value={community} onChange={(event) => setCommunity(event.target.value)}>
          <option value="">{t("questions.form.none")}</option>
          {joined.data?.map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>
        {errors.community && <p className="text-meta text-danger">{errors.community}</p>}
      </div>
      <CheckField label={t("upload.rights")} checked={rights} onChange={(event) => setRights(event.target.checked)} error={errors.rights_confirmed} />
      <div className="flex justify-end">
        <button className="sc-btn sc-btn-primary" type="submit" disabled={!ready}>
          {share.isPending ? t("upload.sharing") : t("upload.submit")}
        </button>
      </div>
    </form>
  );
}
