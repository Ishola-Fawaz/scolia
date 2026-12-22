import { useEffect } from "react";
import { useLocation } from "react-router";

/**
 * Once a page's content has loaded, scroll to the item named in the address (such as
 * #comment-…, from a notification), move focus to it and highlight it briefly.
 * The target needs tabIndex={-1}.
 */
export function useScrollToHash(ready: boolean) {
  const { hash } = useLocation();
  useEffect(() => {
    if (!ready || hash.length < 2) return;
    const target = document.getElementById(decodeURIComponent(hash.slice(1)));
    if (!target) return;
    target.scrollIntoView?.({ block: "center" });
    target.focus({ preventScroll: true });
    target.classList.add("sc-arrived");
    const done = () => target.classList.remove("sc-arrived");
    target.addEventListener("animationend", done, { once: true });
  }, [ready, hash]);
}
