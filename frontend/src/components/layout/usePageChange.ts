import { useEffect, useRef, type RefObject } from "react";

const SITE = "Scolia";

/**
 * Keeps the browser tab title in step with the page's heading, and after moving to
 * another page puts focus on the main content and scrolls to the top, so keyboard and
 * screen reader users start on the new page rather than on the link they followed.
 */
export function usePageChange(main: RefObject<HTMLElement | null>, pathname: string) {
  const first = useRef(true);

  useEffect(() => {
    const element = main.current;
    if (!element) return;
    // Headings often arrive after data loads, so watch for them.
    const update = () => {
      const heading = element.querySelector("h1")?.textContent?.trim();
      const title = heading ? `${heading} · ${SITE}` : SITE;
      if (document.title !== title) document.title = title;
    };
    update();
    const observer = new MutationObserver(update);
    observer.observe(element, { childList: true, subtree: true, characterData: true });
    return () => observer.disconnect();
  }, [main]);

  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    const element = main.current;
    // Leave focus alone if the new page already placed it, such as a search box.
    if (element && !element.contains(document.activeElement)) element.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }, [pathname, main]);
}
