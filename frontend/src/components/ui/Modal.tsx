import { useEffect, useId, useRef, type ReactNode } from "react";

/** A dialog that traps attention: Escape or the backdrop closes it, and focus returns afterwards. */
export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const titleId = useId();
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    panel.current?.querySelector<HTMLElement>("input, textarea, button")?.focus();
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      previous?.focus();
    };
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-30 flex items-end justify-center bg-black/40 p-4 sm:items-center" onClick={onClose}>
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="flex w-full max-w-[440px] flex-col gap-4 rounded-lg bg-surface p-5 shadow-(--shadow-float)"
        onClick={(event) => event.stopPropagation()}
      >
        <h2 id={titleId} className="text-title">
          {title}
        </h2>
        {children}
      </div>
    </div>
  );
}

export function ConfirmDialog({
  title,
  body,
  confirm,
  danger = false,
  pending = false,
  onConfirm,
  onClose,
  cancel,
}: {
  title: string;
  body: string;
  confirm: string;
  cancel: string;
  danger?: boolean;
  pending?: boolean;
  onConfirm: () => void;
  onClose: () => void;
}) {
  return (
    <Modal title={title} onClose={onClose}>
      <p className="text-body text-ink-muted">{body}</p>
      <div className="flex justify-end gap-2">
        <button className="sc-btn sc-btn-quiet" type="button" onClick={onClose}>
          {cancel}
        </button>
        <button
          className={`sc-btn ${danger ? "sc-btn-danger" : "sc-btn-primary"}`}
          type="button"
          disabled={pending}
          onClick={onConfirm}
        >
          {confirm}
        </button>
      </div>
    </Modal>
  );
}
