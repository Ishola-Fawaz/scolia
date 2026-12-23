import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ChevronDown, ChevronUp } from "lucide-react";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router";
import { PageTitle } from "../../components/layout/PageTitle";
import { useScrollToHash } from "../../components/layout/useScrollToHash";
import { FormError, TextArea, TextField, fieldErrors } from "../../components/ui/form";
import { Menu, type MenuItem } from "../../components/ui/Menu";
import { ConfirmDialog } from "../../components/ui/Modal";
import { RollingNumber } from "../../components/ui/RollingNumber";
import { api, ApiError } from "../../lib/api";
import { useArrive, useArriving } from "../../lib/motion";
import { shortTime } from "../../lib/time";
import { useSession } from "../auth/session";
import { RemoveDialog } from "../moderation/NoteDialog";
import { ReportDialog, type ReportTarget } from "../moderation/ReportDialog";
import { AuthorName, useAuthorName } from "../posts/Author";
import { PostSkeleton } from "../posts/PostList";
import type { Author } from "../posts/types";
import { BODY_MAX, TITLE_MAX, type Answer, type QuestionDetail, type VoteResult } from "./types";

type Key = ["question", string];

export function QuestionPage() {
  const { t } = useTranslation();
  const { questionId = "" } = useParams();
  const { data: session } = useSession();
  const key: Key = ["question", questionId];
  const question = useQuery({
    queryKey: key,
    queryFn: () => api<QuestionDetail>(`/questions/${questionId}`),
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 1,
  });
  useScrollToHash(question.isSuccess);
  const arriving = useArriving(question.dataUpdatedAt);
  const arrive = useArrive();

  if (question.isPending) return <PostSkeleton />;
  if (question.isError) {
    const missing = question.error instanceof ApiError && question.error.status === 404;
    return (
      <div className="flex flex-col items-start gap-3 px-4 py-6">
        {missing ? (
          <>
            <h1 className="text-title">{t("questions.missingTitle")}</h1>
            <p className="text-body text-ink-muted">{t("questions.missingBody")}</p>
          </>
        ) : (
          <FormError error={question.error} />
        )}
        <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/questions">
          {t("questions.title")}
        </Link>
      </div>
    );
  }

  const q = question.data;
  if (q.status !== "published") {
    return (
      <div className="px-4 py-6">
        <p className="text-body text-ink-muted">{t("questions.removed")}</p>
      </div>
    );
  }
  const signedIn = Boolean(session?.profile);
  const answerCount = q.answers.filter((a) => a.status === "published").length;
  return (
    <div>
      <QuestionBlock question={q} queryKey={key} signedIn={signedIn} />
      <section aria-labelledby="answers-heading">
        <h2 id="answers-heading" className="text-body-strong border-b border-line px-4 py-3">
          {t("questions.answerTitle", { count: answerCount })}
        </h2>
        {!q.answers.length && <p className="text-body px-4 py-6 text-ink-muted">{t("questions.noAnswers")}</p>}
        <div className="relative">
          <AnimatePresence initial={arriving} mode="popLayout">
            {q.answers.map((a, index) => (
              <m.div key={a.id} {...arrive(index)}>
                <AnswerBlock answer={a} question={q} queryKey={key} signedIn={signedIn} />
              </m.div>
            ))}
          </AnimatePresence>
        </div>
      </section>
      {signedIn ? (
        <AnswerForm questionId={q.id} queryKey={key} />
      ) : (
        <p className="text-body px-4 py-6 text-ink-muted">
          <Link className="underline" to="/join">
            {t("questions.signInToAnswer")}
          </Link>
        </p>
      )}
    </div>
  );
}

function Byline({ author, created, edited }: { author: Author; created: string; edited: string | null }) {
  const { t, i18n } = useTranslation();
  return (
    <p className="text-meta text-ink-muted">
      <AuthorName className="sc-name" author={author} />{" "}
      · <time dateTime={created} title={new Date(created).toLocaleString(i18n.language)}>{shortTime(created, Date.now(), i18n.language)}</time>
      {edited && ` · ${t("questions.edited")}`}
    </p>
  );
}

/** Up and down arrows around the score. Updates at once, and rolls back if the server refuses. */
function VoteControl({
  path,
  score,
  vote,
  disabled,
  onChange,
}: {
  path: string;
  score: number;
  vote: -1 | 0 | 1;
  disabled: boolean;
  onChange: (result: VoteResult) => void;
}) {
  const { t } = useTranslation();
  const send = useMutation({
    mutationFn: (value: -1 | 0 | 1) =>
      value === 0 ? api<VoteResult>(path, { method: "DELETE" }) : api<VoteResult>(path, { method: "PUT", body: { value } }),
    onMutate: (value) => {
      const before = { score, vote };
      onChange({ score: score - vote + value, vote: value });
      return before;
    },
    onError: (_error, _value, before) => before && onChange(before),
    onSuccess: onChange,
  });
  const press = (value: -1 | 1) => send.mutate(vote === value ? 0 : value);
  return (
    <div className="flex w-12 shrink-0 flex-col items-center gap-1">
      <button
        className="sc-iconbtn"
        type="button"
        aria-label={t("questions.vote.up")}
        aria-pressed={vote === 1}
        disabled={disabled || send.isPending}
        onClick={() => press(1)}
      >
        <ChevronUp className={`sc-icon ${vote === 1 ? "text-ink" : ""}`} aria-hidden strokeWidth={vote === 1 ? 2.5 : 1.75} />
      </button>
      <span className="font-mono text-body-strong" aria-live="polite" aria-label={t("questions.vote.score", { count: score })}>
        <span className="sr-only">{score}</span>
        <RollingNumber value={score} />
      </span>
      <button
        className="sc-iconbtn"
        type="button"
        aria-label={t("questions.vote.down")}
        aria-pressed={vote === -1}
        disabled={disabled || send.isPending}
        onClick={() => press(-1)}
      >
        <ChevronDown className="sc-icon" aria-hidden strokeWidth={vote === -1 ? 2.5 : 1.75} />
      </button>
      {send.error && (
        <p role="alert" className="text-meta w-40 text-center text-danger">
          {send.error instanceof ApiError ? send.error.message : String(send.error)}
        </p>
      )}
    </div>
  );
}

function useUpdateQuestion(queryKey: Key) {
  const queryClient = useQueryClient();
  return (change: (q: QuestionDetail) => QuestionDetail) =>
    queryClient.setQueryData<QuestionDetail>(queryKey, (q) => (q ? change(q) : q));
}

function QuestionBlock({ question: q, queryKey, signedIn }: { question: QuestionDetail; queryKey: Key; signedIn: boolean }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const update = useUpdateQuestion(queryKey);
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [reporting, setReporting] = useState(false);
  const [moderating, setModerating] = useState(false);
  const remove = useMutation({
    mutationFn: () => api(`/questions/${q.id}`, { method: "DELETE" }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["questions"] });
      navigate("/questions");
    },
  });
  const items: MenuItem[] = q.viewer.own
    ? [
        { label: t("questions.edit"), onSelect: () => setEditing(true) },
        { label: t("questions.delete"), onSelect: () => setConfirming(true), danger: true },
      ]
    : signedIn
      ? [
          { label: t("questions.report"), onSelect: () => setReporting(true) },
          ...(q.viewer.moderate && q.community
            ? [{ label: t("moderation.remove.action"), onSelect: () => setModerating(true), danger: true }]
            : []),
        ]
      : [];
  return (
    <article className="flex gap-3 border-b border-line px-4 py-5" aria-labelledby="question-title">
      <VoteControl
        path={`/questions/${q.id}/vote`}
        score={q.score}
        vote={q.viewer.vote}
        disabled={!signedIn || q.viewer.own}
        onChange={(r) => update((d) => ({ ...d, score: r.score, viewer: { ...d.viewer, vote: r.vote } }))}
      />
      <div className="flex min-w-0 flex-1 flex-col gap-3">
        {editing ? (
          <QuestionEditor question={q} queryKey={queryKey} onDone={() => setEditing(false)} />
        ) : (
          <>
            <div className="flex items-start justify-between gap-2">
              <PageTitle id="question-title">{q.title}</PageTitle>
              {items.length > 0 && <Menu label={t("questions.more_options")} items={items} />}
            </div>
            {q.community && (
              <p className="text-meta">
                <Link className="sc-post-community hover:underline" to={`/c/${q.community.slug}`}>
                  {q.community.name}
                </Link>
              </p>
            )}
            <div className="sc-prose" dangerouslySetInnerHTML={{ __html: q.body_html }} />
            <Byline author={q.author} created={q.created_at} edited={q.edited_at} />
          </>
        )}
        <FormError error={remove.error} />
      </div>
      <AnimatePresence>
        {confirming && (
          <ConfirmDialog
            key="delete"
            title={t("questions.deleteQuestion")}
            body={t("questions.deleteQuestionBody")}
            confirm={t("questions.delete")}
            cancel={t("common.cancel")}
            danger
            pending={remove.isPending}
            onConfirm={() => remove.mutate(undefined, { onSettled: () => setConfirming(false) })}
            onClose={() => setConfirming(false)}
          />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {reporting && <ReportDialog key="report" target={{ target_type: "question", target_id: q.id }} onClose={() => setReporting(false)} />}
      </AnimatePresence>
      <AnimatePresence>
        {moderating && q.community && (
          <RemoveDialog
            key="moderate"
            community={q.community.slug}
            target={{ target_type: "question", target_id: q.id }}
            onRemoved={() => {
              void queryClient.invalidateQueries({ queryKey: ["questions"] });
              void queryClient.invalidateQueries({ queryKey });
            }}
            onClose={() => setModerating(false)}
          />
        )}
      </AnimatePresence>
    </article>
  );
}

function QuestionEditor({ question: q, queryKey, onDone }: { question: QuestionDetail; queryKey: Key; onDone: () => void }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [title, setTitle] = useState(q.title);
  const [body, setBody] = useState(q.body);
  const save = useMutation({
    mutationFn: () => api<QuestionDetail>(`/questions/${q.id}`, { method: "PATCH", body: { title, body } }),
    onSuccess: (updated) => {
      queryClient.setQueryData(queryKey, updated);
      onDone();
    },
  });
  const errors = fieldErrors(save.error);
  return (
    <form
      className="flex flex-col gap-3"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        save.mutate();
      }}
    >
      {!Object.keys(errors).length && <FormError error={save.error} />}
      <TextField label={t("questions.form.title")} value={title} maxLength={TITLE_MAX} onChange={(e) => setTitle(e.target.value)} error={errors.title} />
      <TextArea label={t("questions.form.body")} value={body} rows={6} maxLength={BODY_MAX} onChange={(e) => setBody(e.target.value)} error={errors.body} />
      <div className="flex justify-end gap-2">
        <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={onDone}>
          {t("common.cancel")}
        </button>
        <button className="sc-btn sc-btn-primary sc-btn-sm" type="submit" disabled={save.isPending}>
          {t("questions.save")}
        </button>
      </div>
    </form>
  );
}

function AnswerBlock({
  answer: a,
  question: q,
  queryKey,
  signedIn,
}: {
  answer: Answer;
  question: QuestionDetail;
  queryKey: Key;
  signedIn: boolean;
}) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const update = useUpdateQuestion(queryKey);
  const [editing, setEditing] = useState(false);
  const [body, setBody] = useState(a.body);
  const [confirming, setConfirming] = useState(false);
  const [reporting, setReporting] = useState<ReportTarget | null>(null);
  const [moderating, setModerating] = useState(false);
  const nameOf = useAuthorName();
  // The check draws itself when the answer is accepted while you watch, not when the page opens.
  const [wasAccepted, setWasAccepted] = useState(a.accepted);
  const [justAccepted, setJustAccepted] = useState(false);
  if (a.accepted !== wasAccepted) {
    setWasAccepted(a.accepted);
    setJustAccepted(a.accepted);
  }
  const refresh = () => void queryClient.invalidateQueries({ queryKey });
  const accept = useMutation({
    mutationFn: () =>
      a.accepted
        ? api<QuestionDetail>(`/questions/${q.id}/accepted`, { method: "DELETE" })
        : api<QuestionDetail>(`/questions/${q.id}/accepted`, { method: "PUT", body: { answer_id: a.id } }),
    onSuccess: (updated) => queryClient.setQueryData(queryKey, updated),
  });
  const save = useMutation({
    mutationFn: () => api<Answer>(`/answers/${a.id}`, { method: "PATCH", body: { body } }),
    onSuccess: (updated) => {
      update((d) => ({ ...d, answers: d.answers.map((x) => (x.id === a.id ? { ...updated, accepted: x.accepted } : x)) }));
      setEditing(false);
    },
  });
  const remove = useMutation({
    mutationFn: () => api(`/answers/${a.id}`, { method: "DELETE" }),
    onSuccess: refresh,
    onSettled: () => setConfirming(false),
  });

  if (a.status !== "published" || !a.author) {
    return (
      <div className="text-meta border-b border-line px-4 py-4 text-ink-muted">
        {a.status === "removed" ? t("questions.removedAnswer") : t("questions.hiddenAnswer")}
      </div>
    );
  }
  const items: MenuItem[] = a.viewer.own
    ? [
        { label: t("questions.edit"), onSelect: () => setEditing(true) },
        { label: t("questions.delete"), onSelect: () => setConfirming(true), danger: true },
      ]
    : signedIn
      ? [
          { label: t("questions.report"), onSelect: () => setReporting({ target_type: "answer", target_id: a.id }) },
          ...(a.viewer.moderate && q.community
            ? [{ label: t("moderation.remove.action"), onSelect: () => setModerating(true), danger: true }]
            : []),
        ]
      : [];
  return (
    <article
      id={`answer-${a.id}`}
      tabIndex={-1}
      className={`flex gap-3 border-b border-line px-4 py-5 outline-none transition-colors duration-300 ${a.accepted ? "bg-accepted-soft/40" : ""}`}
      aria-label={t("questions.answeredBy", { name: nameOf(a.author) })}
    >
      <VoteControl
        path={`/answers/${a.id}/vote`}
        score={a.score}
        vote={a.viewer.vote}
        disabled={!signedIn || a.viewer.own}
        onChange={(r) =>
          update((d) => ({
            ...d,
            answers: d.answers.map((x) => (x.id === a.id ? { ...x, score: r.score, viewer: { ...x.viewer, vote: r.vote } } : x)),
          }))
        }
      />
      <div className="flex min-w-0 flex-1 flex-col gap-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {a.accepted && (
              <span className={`sc-accepted ${justAccepted ? "sc-pop" : ""}`}>
                <svg className="sc-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
                  <path d="M20 6 9 17l-5-5" pathLength={1} className={justAccepted ? "sc-draw" : undefined} />
                </svg>
                {t("questions.accepted")}
              </span>
            )}
            {q.viewer.own && (
              <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" aria-pressed={a.accepted} disabled={accept.isPending} onClick={() => accept.mutate()}>
                {a.accepted ? t("questions.unaccept") : t("questions.accept")}
              </button>
            )}
          </div>
          {items.length > 0 && <Menu label={t("questions.more_options")} items={items} />}
        </div>
        {editing ? (
          <form
            className="flex flex-col gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              save.mutate();
            }}
          >
            <FormError error={save.error} />
            <TextArea label={t("questions.yourAnswer")} value={body} rows={6} maxLength={BODY_MAX} onChange={(e) => setBody(e.target.value)} />
            <div className="flex justify-end gap-2">
              <button className="sc-btn sc-btn-quiet sc-btn-sm" type="button" onClick={() => setEditing(false)}>
                {t("common.cancel")}
              </button>
              <button className="sc-btn sc-btn-primary sc-btn-sm" type="submit" disabled={!body.trim() || save.isPending}>
                {t("questions.save")}
              </button>
            </div>
          </form>
        ) : (
          <div className="sc-prose" dangerouslySetInnerHTML={{ __html: a.body_html }} />
        )}
        <Byline author={a.author} created={a.created_at} edited={a.edited_at} />
        <FormError error={accept.error ?? remove.error} />
      </div>
      <AnimatePresence>
        {confirming && (
          <ConfirmDialog
            key="delete"
            title={t("questions.deleteAnswer")}
            body={t("questions.deleteAnswerBody")}
            confirm={t("questions.delete")}
            cancel={t("common.cancel")}
            danger
            pending={remove.isPending}
            onConfirm={() => remove.mutate()}
            onClose={() => setConfirming(false)}
          />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {reporting && <ReportDialog key="report" target={reporting} onClose={() => setReporting(null)} />}
      </AnimatePresence>
      <AnimatePresence>
        {moderating && q.community && (
          <RemoveDialog
            key="moderate"
            community={q.community.slug}
            target={{ target_type: "answer", target_id: a.id }}
            onRemoved={refresh}
            onClose={() => setModerating(false)}
          />
        )}
      </AnimatePresence>
    </article>
  );
}

function AnswerForm({ questionId, queryKey }: { questionId: string; queryKey: Key }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [body, setBody] = useState("");
  const send = useMutation({
    mutationFn: () => api<Answer>(`/questions/${questionId}/answers`, { method: "POST", body: { body } }),
    onSuccess: () => {
      setBody("");
      void queryClient.invalidateQueries({ queryKey });
    },
  });
  const over = body.length > BODY_MAX;
  return (
    <form
      className="flex flex-col gap-3 px-4 py-5"
      onSubmit={(event) => {
        event.preventDefault();
        send.mutate();
      }}
    >
      <h2 className="text-body-strong">{t("questions.yourAnswer")}</h2>
      <FormError error={send.error} />
      <textarea
        className="sc-textarea"
        aria-label={t("questions.answerLabel")}
        placeholder={t("questions.answerPlaceholder")}
        rows={6}
        value={body}
        onChange={(e) => setBody(e.target.value)}
        data-cursor="text"
      />
      <div className="flex items-center justify-end gap-3">
        <span className={`sc-composer-count ${over ? "text-danger" : ""}`}>
          {body.length} / {BODY_MAX}
        </span>
        <button className="sc-btn sc-btn-primary sc-btn-sm" type="submit" disabled={!body.trim() || over || send.isPending}>
          {send.isPending ? t("questions.posting") : t("questions.postAnswer")}
        </button>
      </div>
    </form>
  );
}
