import { useRef, useState, ViewTransition } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, Outlet, useLocation } from "react-router";
import { useSession } from "../../features/auth/session";
import { Avatar } from "../ui/Avatar";
import { Dock } from "./Dock";
import { Logo } from "./Logo";
import { BarTitle } from "./PageTitle";
import { Rail } from "./Rail";
import { ThemeSwitch } from "./ThemeSwitch";
import { usePageChange } from "./usePageChange";

export function AppShell() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const { data: session } = useSession();
  const main = useRef<HTMLElement>(null);
  // The page's large title, which the top bar shows once it has scrolled under the bar.
  const [barTitle, setBarTitle] = useState<string | null>(null);
  usePageChange(main, pathname);
  // Signed-in people pick a username before using the rest of Scolia.
  if (session && !session.profile && pathname !== "/welcome") return <Navigate to="/welcome" replace />;
  const name = session?.profile ? (session.profile.display_name ?? session.profile.username) : "";

  return (
    <BarTitle value={setBarTitle}>
      <div className="sc-shell mx-auto flex min-h-dvh max-w-[1140px] justify-center">
        <a href="#content" className="sc-btn sc-btn-primary sr-only z-20 focus:not-sr-only focus:fixed focus:top-2 focus:left-2">
          {t("nav.skip")}
        </a>
        <Rail />
        <div className="w-full max-w-(--feed-width) min-w-0 border-line sm:border-x">
          <header className="sc-bar flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3">
            <Link to="/" className="sm:hidden">
              <Logo mark />
            </Link>
            <div className="sc-bar-switch">
              <ThemeSwitch />
            </div>
            {/* Hidden from screen readers, which already have the page's own title. */}
            {barTitle && (
              <p className="sc-bar-title" aria-hidden>
                {barTitle}
              </p>
            )}
            {session?.profile ? (
              <Link to="/profile" className="rounded-full" aria-label={t("nav.yourProfile")} data-cursor="link">
                <Avatar name={name} size="sm" />
              </Link>
            ) : session === null ? (
              <div className="flex gap-2">
                <Link className="sc-btn sc-btn-quiet sc-btn-sm" to="/sign-in" data-cursor="link">
                  {t("auth.signIn.link")}
                </Link>
                <Link className="sc-btn sc-btn-outline sc-btn-sm" to="/join" data-cursor="link">
                  {t("auth.join.link")}
                </Link>
              </div>
            ) : (
              <span />
            )}
          </header>
          <main id="content" ref={main} tabIndex={-1} className="pb-28 outline-none sm:pb-8">
            {/* Moving to another page glides the new one in (components.css, Page changes).
                Keyed by path, so a new search or tab on the same page doesn't animate. */}
            <ViewTransition key={pathname} default="none" enter="sc-page-in" exit="sc-page-out">
              <Outlet />
            </ViewTransition>
          </main>
        </div>
        {/* Search, trending communities and suggested questions go here. */}
        <div className="hidden w-(--aside-width) shrink-0 lg:block" />
        <Dock />
      </div>
    </BarTitle>
  );
}
