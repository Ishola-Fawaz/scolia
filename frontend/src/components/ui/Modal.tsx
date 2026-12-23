import * as m from "motion/react-m";
import { useEffect, useId, useLayoutEffect, useRef, type ReactNode } from "react";
import { spring, useMotionReady } from "../../lib/motion";

// Where the last tap or click landed, so a dialog it opens can grow out of that spot.
let lastPointer: { x: number; y: number; at: number } | null = null;
if (typeof document !== "undefined") {
  document.addEventListener(
    "pointerdown",
    (event) => (lastPointer = { x: event.clientX, y: event.clientY, at: event.timeStamp }),
    { capture: true, passive: true },
  );
}

/** A dialog that traps attention: Escape or the backdrop closes it, and focus returns afterwards. */
export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const titleId = useId();
  const panel = useRef<HTMLDivElement>(null);
  const ready = useMotionReady();
  useLayoutEffect(() => {
    // Only a tap in the last second counts; dialogs opened from the keyboard grow from their centre.
    // offsetLeft and offsetTop ignore the starting scale, and the backdrop sits at the window's corner.
    const element = panel.current;
    if (!element || !lastPointer || performance.now() - lastPointer.at > 1000) return;
    element.style.transformOrigin = `${lastPointer.x - element.offsetLeft}px ${lastPointer.y - element.offsetTop}px`;
  }, []);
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
    <m.div
      className="fixed inset-0 z-30 flex items-end justify-center bg-black/40 p-4 sm:items-center"
      // The plain cursor: a dialog opened from a post isn't a place to open the post.
      data-cursor=""
      onClick={onClose}
      initial={ready ? { opacity: 0 } : false}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.2 }}
    >
      <m.div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="flex w-full max-w-[440px] flex-col gap-4 rounded-lg bg-surface p-5 shadow-(--shadow-float)"
        onClick={(event) => event.stopPropagation()}
        initial={ready ? { opacity: 0, scale: 0.9 } : false}
        animate={{ opacity: 1, scale: 1 }}
        transition={spring.snappy}
      >
        <h2 id={titleId} className="text-title">
          {title}
        </h2>
        {children}
      </m.div>
    </m.div>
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
