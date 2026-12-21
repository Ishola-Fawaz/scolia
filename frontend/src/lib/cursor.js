/**
 * Scolia custom cursor (desktop, fine pointers only).
 * Usage: import { initScoliaCursor } from "./lib/cursor.js";
 *        const stop = initScoliaCursor();   // call once on app start; stop() removes it
 * Mark elements:  data-cursor="link"   → ring grows over buttons and links
 *                 data-cursor="label" data-cursor-label="Open" → black pill with a word
 *                 data-cursor="text"   → native text cursor
 * Off on touch screens and when the system asks for reduced motion (live).
 * Styles: .sc-cursor-on / .sc-cursor-dot / .sc-cursor-ring in styles/components.css.
 */
export function initScoliaCursor(root = document.body) {
  const fine = window.matchMedia("(pointer: fine)");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const dot = document.createElement("span"); dot.className = "sc-cursor-dot";
  const ring = document.createElement("span"); ring.className = "sc-cursor-ring";
  for (const el of [dot, ring]) { el.setAttribute("aria-hidden", "true"); el.style.position = "fixed"; el.style.zIndex = "9999"; el.hidden = true; }
  root.append(ring, dot);
  let x = 0, y = 0, rx = 0, ry = 0, raf = 0;
  const on = () => fine.matches && !reduce.matches;
  const place = (el, px, py) => { el.style.transform = `translate(${px}px, ${py}px) translate(-50%, -50%)`; };
  const loop = () => {
    rx += (x - rx) * 0.2; ry += (y - ry) * 0.2; place(ring, rx, ry);
    raf = Math.abs(x - rx) > 0.1 || Math.abs(y - ry) > 0.1 ? requestAnimationFrame(loop) : 0;
  };
  const apply = () => {
    const enabled = on();
    document.documentElement.classList.toggle("sc-cursor-on", enabled);
    if (!enabled) { dot.hidden = ring.hidden = true; if (raf) { cancelAnimationFrame(raf); raf = 0; } }
  };
  const move = (e) => {
    if (!on()) return;
    x = e.clientX; y = e.clientY; place(dot, x, y);
    const t = e.target.closest?.("[data-cursor]"); const kind = t ? t.getAttribute("data-cursor") : "";
    ring.className = "sc-cursor-ring" + (kind === "link" ? " is-link" : kind === "label" ? " is-label" : "");
    ring.textContent = kind === "label" ? t.getAttribute("data-cursor-label") || "" : "";
    const hideDot = kind === "label" || kind === "text";
    dot.hidden = hideDot; ring.hidden = kind === "text";
    document.documentElement.classList.toggle("sc-cursor-on", kind !== "text");
    if (!raf) raf = requestAnimationFrame(loop);
  };
  const leave = () => { dot.hidden = ring.hidden = true; };
  window.addEventListener("pointermove", move);
  document.addEventListener("pointerleave", leave);
  fine.addEventListener("change", apply); reduce.addEventListener("change", apply);
  apply();
  return () => {
    window.removeEventListener("pointermove", move); document.removeEventListener("pointerleave", leave);
    fine.removeEventListener("change", apply); reduce.removeEventListener("change", apply);
    if (raf) cancelAnimationFrame(raf); dot.remove(); ring.remove(); document.documentElement.classList.remove("sc-cursor-on");
  };
}
