import { createContext, useContext, useEffect } from "react";

/** Tells AppShell's top bar the current page's title, or null for a page without one. */
export const BarTitle = createContext<(title: string | null) => void>(() => {});

/**
 * A page's large title (its h1). As you scroll it under the top bar it shrinks and fades, and
 * the bar shows the title instead (DESIGN_SYSTEM.md, Large titles; the CSS is .sc-large-title).
 */
export function PageTitle({ children, id, className = "" }: { children: string; id?: string; className?: string }) {
  const setBarTitle = useContext(BarTitle);
  useEffect(() => {
    setBarTitle(children);
    return () => setBarTitle(null);
  }, [children, setBarTitle]);
  return (
    <h1 id={id} className={`text-title sc-large-title ${className}`}>
      {children}
    </h1>
  );
}
