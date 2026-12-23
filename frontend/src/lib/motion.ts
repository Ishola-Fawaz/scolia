import type { Transition, Variants } from "motion/react";
import { useState, useSyncExternalStore } from "react";

let featuresLoaded = false;
const waiting = new Set<() => void>();

/** Motion's animation code, fetched after the first render (app/providers.tsx). */
export function loadMotionFeatures() {
  return import("./motion-features").then((module) => {
    featuresLoaded = true;
    waiting.forEach((notify) => notify());
    return module.default;
  });
}

/**
 * Whether Motion's animation code has arrived. Until it has, anything that would start
 * hidden (list items rising in, a menu or dialog growing in) starts where it ends instead.
 * Otherwise it would stay invisible until the code arrived, or for good if fetching it failed.
 */
export function useMotionReady(): boolean {
  return useSyncExternalStore(
    (notify) => {
      waiting.add(notify);
      return () => {
        waiting.delete(notify);
      };
    },
    () => featuresLoaded,
    () => false,
  );
}

/**
 * Scolia's three springs (DESIGN_SYSTEM.md, Interaction, motion and the cursor), set the
 * way Apple sets them: how long the movement looks, and how much it bounces. tokens.css has
 * the same springs as CSS curves (--spring-smooth and so on), made from these numbers.
 */
export const spring = {
  /** Page changes and things settling into place: no bounce. */
  smooth: { type: "spring", visualDuration: 0.35, bounce: 0 },
  /** Presses, sliding pills, menus and dialogs: a little bounce. */
  snappy: { type: "spring", visualDuration: 0.3, bounce: 0.2 },
  /** Moments only, such as reacting or accepting an answer. */
  bouncy: { type: "spring", visualDuration: 0.45, bounce: 0.35 },
} satisfies Record<string, Transition>;

/** Seconds between list items rising in. Items past MAX_STAGGERED rise with the last one. */
const STAGGER = 0.04;
const MAX_STAGGERED = 8;

const arrival: Variants = {
  hidden: { opacity: 0, y: 12 },
  shown: (index: number = 0) => ({
    opacity: 1,
    y: 0,
    transition: { ...spring.smooth, delay: Math.min(index, MAX_STAGGERED) * STAGGER },
  }),
  gone: { opacity: 0, scale: 0.98, transition: { duration: 0.15 } },
};

/**
 * Props for list items, as in `const arrive = useArrive()` and <m.li {...arrive(index)}>:
 * each rises into place, moves smoothly when items above it come or go, and fades when it's
 * removed. `index` is its place in the page of results it came with, for the stagger. Put the
 * items in <AnimatePresence initial={useArriving(query.dataUpdatedAt)} mode="popLayout">
 * inside a `relative` container. Until Motion's code is here, items start in place.
 */
export function useArrive() {
  const ready = useMotionReady();
  return (index: number) =>
    ({
      layout: "position",
      variants: arrival,
      initial: ready ? "hidden" : false,
      animate: "shown",
      exit: "gone",
      custom: index,
      transition: { layout: spring.smooth },
    }) as const;
}

/**
 * Whether a list's items should rise in when it appears: only if its data (a query's
 * `dataUpdatedAt`) arrived after this component mounted, and Motion's code is here. A list
 * already in the cache, as when you come back to a page, appears at once. Items that arrive
 * later rise in either way (see useArrive).
 */
export function useArriving(dataUpdatedAt: number): boolean {
  const [mountedAt] = useState(() => Date.now());
  const ready = useMotionReady();
  return ready && dataUpdatedAt >= mountedAt;
}

/** A CSS time in milliseconds: "500ms" as tokens.css writes it, or ".5s" as the built CSS does. */
export function cssTime(value: string): number {
  const time = value.trim();
  return /[^m]s$/.test(time) ? parseFloat(time) * 1000 : parseFloat(time);
}

/** True when the system asks for less motion. */
export function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Below 640px, where the dock replaces the rail. Tailwind's `sm` starts there too. */
const PHONE = "(max-width: 639.98px)";

/** Whether the screen is phone-sized, kept up to date as the window changes size. */
export function usePhoneWidth(): boolean {
  return useSyncExternalStore(
    (notify) => {
      if (typeof window.matchMedia !== "function") return () => {};
      const query = window.matchMedia(PHONE);
      query.addEventListener("change", notify);
      return () => query.removeEventListener("change", notify);
    },
    () => typeof window.matchMedia === "function" && window.matchMedia(PHONE).matches,
    () => false,
  );
}
