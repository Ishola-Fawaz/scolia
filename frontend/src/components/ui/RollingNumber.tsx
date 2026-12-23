import { AnimatePresence, type Variants } from "motion/react";
import * as m from "motion/react-m";
import { useState } from "react";
import { spring, useMotionReady } from "../../lib/motion";

// A digit that changes rolls out of its window and the new one rolls in: upwards when the
// number grows, downwards when it shrinks.
const roll: Variants = {
  enter: (up: boolean) => ({ y: up ? "100%" : "-100%", opacity: 0 }),
  shown: { y: 0, opacity: 1 },
  leave: (up: boolean) => ({ y: up ? "-100%" : "100%", opacity: 0 }),
};

/**
 * A number whose digits roll to a new value, like a mechanical counter (DESIGN_SYSTEM.md,
 * Moments). It's hidden from screen readers: give the element around it the number as text
 * or as its label.
 */
export function RollingNumber({ value }: { value: number }) {
  const ready = useMotionReady();
  const [shown, setShown] = useState(value);
  const [up, setUp] = useState(true);
  if (value !== shown) {
    setUp(value > shown);
    setShown(value);
  }
  const digits = String(Math.abs(value)).split("");
  return (
    <span className="sc-roll" aria-hidden>
      {value < 0 && "-"}
      {digits.map((digit, index) => (
        // Keyed by place (ones, tens and so on), so only the places that change roll.
        <span key={digits.length - index} className="sc-roll-place">
          <AnimatePresence initial={false} mode="popLayout" custom={up}>
            <m.span
              key={digit}
              className="sc-roll-digit"
              custom={up}
              variants={roll}
              initial={ready ? "enter" : false}
              animate="shown"
              exit="leave"
              transition={spring.snappy}
            >
              {digit}
            </m.span>
          </AnimatePresence>
        </span>
      ))}
    </span>
  );
}
