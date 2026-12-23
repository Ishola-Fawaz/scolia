import type { CSSProperties } from "react";
import { prefersReducedMotion } from "../../lib/motion";

const RAYS = [0, 45, 90, 135, 180, 225, 270, 315];

/**
 * A small burst of rays around an icon, for a moment such as reacting to a post (DESIGN_SYSTEM.md,
 * Moments). Put it in a `relative` box with the icon. Each new `play` number plays it again; 0
 * shows nothing. It's left out when the system asks for less motion. The CSS is .sc-burst.
 */
export function Burst({ play }: { play: number }) {
  if (!play || prefersReducedMotion()) return null;
  return (
    <span key={play} className="sc-burst" aria-hidden>
      {RAYS.map((angle) => (
        <i key={angle} style={{ "--angle": `${angle}deg` } as CSSProperties} />
      ))}
    </span>
  );
}
