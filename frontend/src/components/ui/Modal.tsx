import { useDragControls, useIsPresent, useMotionValue, type PanInfo } from "motion/react";
import * as m from "motion/react-m";
import { useEffect, useId, useLayoutEffect, useRef, useState, type PointerEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { prefersReducedMotion, spring, useMotionReady, usePhoneWidth } from "../../lib/motion";

// Where the last tap or click landed, so a dialog it opens can grow out of that spot.
let lastPointer: { x: number; y: number; at: number } | null = null;
if (typeof document !== "undefined") {
  document.addEventListener(
    "pointerdown",
    (event) => (lastPointer = { x: event.clientX, y: event.clientY, at: event.timeStamp }),
    { capture: true, passive: true },
  );
}

/** A sheet pulled down this far (a share of its height), or flicked down this fast, closes. */
const CLOSE_SHARE = 0.25;
const CLOSE_SPEED = 500; // px per second

/**
 * A dialog that traps attention: Escape or the backdrop closes it, and focus returns afterwards.
 * Put it in <AnimatePresence> so it can animate away. On a desktop it grows out of the point you
 * tapped; on a phone it's a sheet that rises from the bottom edge and can be pulled down to close.
 */
export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const titleId = useId();
  const panel = useRef<HTMLDivElement>(null);
  const ready = useMotionReady();
  const phone = usePhoneWidth();
  // A phone sheet slides up from the bottom edge; with reduced motion it only fades in place.
  const slide = phone && !prefersReducedMotion();
  // Once it's closing, it lets taps through to the page.
  const present = useIsPresent();
  const drag = useDragControls();
  // The sheet's distance below where it sits open. The backdrop darkens as the sheet rises and
  // lightens as it's pulled down.
  const [offscreen] = useState(() => window.innerHeight);
  const y = useMotionValue(0);
  // Clear from the first frame when the sheet rises from below, so the page never flashes dark.
  const shade = useMotionValue(slide && ready ? 0 : 1);
  // Not useTransform, which would bring Motion's interpolation into the first download.
  useEffect(() => y.on("change", (offset) => shade.set(Math.min(1, Math.max(0, 1 - offset / offscreen)))), [y, shade, offscreen]);
  useLayoutEffect(() => {
    // Only a tap in the last second counts; dialogs opened from the keyboard grow from their centre.
    // offsetLeft and offsetTop ignore the starting scale, and the backdrop sits at the window's corner.
    const element = panel.current;
    if (phone || !element || !lastPointer || performance.now() - lastPointer.at > 1000) return;
    element.style.transformOrigin = `${lastPointer.x - element.offsetLeft}px ${lastPointer.y - element.offsetTop}px`;
  }, [phone]);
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
  // The handle and the title start a pull, so text fields and buttons keep their own gestures.
  const pull = phone ? (event: PointerEvent) => drag.start(event) : undefined;
  const release = (_: unknown, info: PanInfo) => {
    const height = panel.current?.offsetHeight ?? offscreen;
    if (info.offset.y > height * CLOSE_SHARE || info.velocity.y > CLOSE_SPEED) onClose();
  };
  // In <body>, so no moving list item or page change can shift or clip it.
  return createPortal(
    <div
      className="fixed inset-0 z-30 flex items-end justify-center sm:items-center sm:p-4"
      // The plain cursor: a dialog opened from a post isn't a place to open the post.
      data-cursor=""
      style={present ? undefined : { pointerEvents: "none" }}
    >
      <m.div
        className="sc-backdrop"
        onClick={onClose}
        style={slide ? { opacity: shade } : undefined}
        initial={slide || !ready ? false : { opacity: 0 }}
        animate={slide ? undefined : { opacity: 1 }}
        exit={slide ? undefined : { opacity: 0 }}
        transition={{ duration: 0.2 }}
      />
      <m.div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={phone ? "sc-sheet" : "sc-dialog"}
        style={phone ? { y } : undefined}
        drag={phone ? "y" : false}
        dragControls={drag}
        dragListener={false}
        dragConstraints={{ top: 0, bottom: 0 }}
        dragElastic={{ top: 0, bottom: 1 }}
        dragTransition={{ bounceStiffness: 400, bounceDamping: 40 }}
        onDragEnd={release}
        initial={ready ? (slide ? { y: offscreen } : phone ? { opacity: 0 } : { opacity: 0, scale: 0.9 }) : false}
        animate={phone ? { y: 0, opacity: 1 } : { opacity: 1, scale: 1 }}
        exit={slide ? { y: offscreen } : { opacity: 0, scale: 0.96, transition: { duration: 0.12 } }}
        transition={phone ? spring.smooth : spring.snappy}
      >
        {phone && <div className="sc-sheet-handle" onPointerDown={pull} aria-hidden />}
        <h2 id={titleId} className={`text-title ${phone ? "sc-sheet-pull" : ""}`} onPointerDown={pull}>
          {title}
        </h2>
        {children}
      </m.div>
    </div>,
    document.body,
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
