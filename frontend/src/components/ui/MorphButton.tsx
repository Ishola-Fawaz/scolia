import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { useLayoutEffect, useRef, type ButtonHTMLAttributes } from "react";
import { prefersReducedMotion, spring, useMotionReady } from "../../lib/motion";

/**
 * A pill button whose label changes in place, as "Follow" becomes "Following" (DESIGN_SYSTEM.md,
 * Moments): the pill stretches or shrinks to the new label on the snappy spring while the old
 * label rises away and the new one rises in. Its accessible name is the current label.
 *
 * The width is animated in CSS (.sc-morph) rather than with Motion's layout animations, which
 * would hold a transform on the button and stop it sinking when pressed.
 */
export function MorphButton({ label, className = "", ...props }: { label: string } & ButtonHTMLAttributes<HTMLButtonElement>) {
  const ready = useMotionReady();
  const button = useRef<HTMLButtonElement>(null);
  const width = useRef<number | null>(null);
  useLayoutEffect(() => {
    const element = button.current;
    if (!element) return;
    // Mid-change, start from the width it has reached; otherwise from the last label's width.
    const from = element.style.width ? element.getBoundingClientRect().width : width.current;
    element.style.width = "";
    const to = element.getBoundingClientRect().width;
    width.current = to;
    if (from === null || Math.abs(from - to) < 1 || !ready || prefersReducedMotion()) return;
    element.style.width = `${from}px`;
    void element.offsetWidth; // so the browser sees the old width before the new one
    element.style.width = `${to}px`;
    const settle = (event: TransitionEvent) => {
      if (event.propertyName !== "width") return;
      element.style.width = "";
      element.removeEventListener("transitionend", settle);
    };
    element.addEventListener("transitionend", settle);
    return () => element.removeEventListener("transitionend", settle);
  }, [label, ready]);
  return (
    <button ref={button} className={`sc-morph ${className}`} aria-label={label} {...props}>
      <AnimatePresence mode="popLayout" initial={false}>
        <m.span
          key={label}
          className="inline-block"
          initial={ready ? { opacity: 0, y: 8 } : false}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={spring.snappy}
        >
          {label}
        </m.span>
      </AnimatePresence>
    </button>
  );
}
