import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { FormError, TextArea } from "../../components/ui/form";
import { Modal } from "../../components/ui/Modal";
import { api } from "../../lib/api";
import { NOTE_MAX } from "./types";

/**
 * Confirm a moderation decision, with a note for the member it affects. They see the note,
 * though not who wrote it, and can appeal.
 */
export function NoteDialog({
  title,
  body,
  confirm,
  danger = true,
  onConfirm,
  onClose,
}: {
  title: string;
  body: string;
  confirm: string;
  danger?: boolean;
  onConfirm: (note: string | null) => Promise<unknown>;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [note, setNote] = useState("");
  const send = useMutation({ mutationFn: () => onConfirm(note.trim() || null), onSuccess: onClose });
  return (
    <Modal title={title} onClose={onClose}>
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          send.mutate();
        }}
      >
        <p className="text-body text-ink-muted">{body}</p>
        <FormError error={send.error} />
        <TextArea label={t("moderation.note")} value={note} maxLength={NOTE_MAX} rows={3} onChange={(event) => setNote(event.target.value)} />
        <div className="flex justify-end gap-2">
          <button className="sc-btn sc-btn-quiet" type="button" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button className={`sc-btn ${danger ? "sc-btn-danger" : "sc-btn-primary"}`} type="submit" disabled={send.isPending}>
            {confirm}
          </button>
        </div>
      </form>
    </Modal>
  );
}

export type RemovalTarget = { target_type: "post" | "comment" | "question" | "answer" | "resource"; target_id: string };

/** A community's moderator removes something posted in it. */
export function RemoveDialog({
  community,
  target,
  onRemoved,
  onClose,
}: {
  community: string;
  target: RemovalTarget;
  onRemoved: () => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <NoteDialog
      title={t(`moderation.remove.title.${target.target_type}`)}
      body={t("moderation.remove.body")}
      confirm={t("moderation.remove.submit")}
      onConfirm={async (note) => {
        await api(`/communities/${community}/removals`, { method: "POST", body: { ...target, note } });
        onRemoved();
      }}
      onClose={onClose}
    />
  );
}
