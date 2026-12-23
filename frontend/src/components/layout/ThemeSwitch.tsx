import { useState } from "react";
import { flushSync } from "react-dom";
import { useTranslation } from "react-i18next";
import { cssTime, prefersReducedMotion } from "../../lib/motion";
import { getTheme, setTheme, type Theme } from "../../lib/theme";

const themes: Theme[] = ["light", "dark", "system"];

/**
 * Makes the change, and where the browser can, spreads the new look out in a circle from
 * `origin` on the smooth spring. Without view transitions, or with reduced motion, it
 * simply switches.
 */
function reveal(origin: { x: number; y: number }, change: () => void) {
  const root = document.documentElement;
  if (typeof document.startViewTransition !== "function" || prefersReducedMotion()) {
    change();
    return;
  }
  root.classList.add("sc-theme-reveal");
  const transition = document.startViewTransition(() => flushSync(change));
  transition.ready
    .then(() => {
      const style = getComputedStyle(root);
      const { x, y } = origin;
      const radius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
      root.animate(
        { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
        {
          duration: cssTime(style.getPropertyValue("--spring-smooth-duration")) || 500,
          easing: style.getPropertyValue("--spring-smooth").trim() || "ease-out",
          pseudoElement: "::view-transition-new(root)",
        },
      );
    })
    .catch(() => undefined); // Skipped, for example by a page change starting: the theme still changed.
  void transition.finished.finally(() => root.classList.remove("sc-theme-reveal"));
}

export function ThemeSwitch() {
  const { t } = useTranslation();
  const [current, setCurrent] = useState(getTheme);
  return (
    <div role="group" aria-label={t("theme.label")} className="flex gap-1">
      {themes.map((theme) => (
        <button
          key={theme}
          type="button"
          className="sc-chip"
          aria-pressed={current === theme}
          data-cursor="link"
          onClick={(event) => {
            if (theme === current) return;
            // From the pointer, or from the button's centre when pressed from the keyboard.
            const box = event.currentTarget.getBoundingClientRect();
            const origin = event.detail
              ? { x: event.clientX, y: event.clientY }
              : { x: box.left + box.width / 2, y: box.top + box.height / 2 };
            reveal(origin, () => {
              setTheme(theme);
              setCurrent(theme);
            });
          }}
        >
          {t(`theme.${theme}`)}
        </button>
      ))}
    </div>
  );
}
