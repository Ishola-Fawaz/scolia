import { MoreHorizontal } from "lucide-react";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useEffect, useRef, useState } from "react";
import { spring, useMotionReady } from "../../lib/motion";

export type MenuItem = { label: string; onSelect: () => void; danger?: boolean };

/** A "More options" button with a short list of actions. */
export function Menu({ label, items }: { label: string; items: MenuItem[] }) {
  const [open, setOpen] = useState(false);
  const ready = useMotionReady();
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    root.current?.querySelector<HTMLElement>("[role=menuitem]")?.focus();
    const close = (event: Event) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !root.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("keydown", close);
    document.addEventListener("pointerdown", close);
    return () => {
      document.removeEventListener("keydown", close);
      document.removeEventListener("pointerdown", close);
    };
  }, [open]);
  if (!items.length) return null;
  return (
    <div ref={root} className="relative">
      <button
        className="sc-iconbtn"
        type="button"
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        data-cursor="link"
      >
        <MoreHorizontal className="sc-icon" aria-hidden />
      </button>
      <AnimatePresence>
        {open && (
          // Grows out of the button it belongs to, and fades when it closes.
          <m.div
            role="menu"
            data-cursor=""
            className="absolute end-0 top-10 z-20 flex min-w-44 origin-top-right flex-col rounded-md bg-surface p-1 shadow-(--shadow-float) rtl:origin-top-left"
            initial={ready ? { opacity: 0, scale: 0.92, y: -4 } : false}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, transition: { duration: 0.12 } }}
            transition={spring.snappy}
          >
            {items.map((item) => (
              <button
                key={item.label}
                role="menuitem"
                type="button"
                className={`text-body rounded-sm px-3 py-2 text-start hover:bg-hover focus-visible:bg-hover ${item.danger ? "text-danger" : ""}`}
                onClick={() => {
                  setOpen(false);
                  item.onSelect();
                }}
              >
                {item.label}
              </button>
            ))}
          </m.div>
        )}
      </AnimatePresence>
    </div>
  );
}
