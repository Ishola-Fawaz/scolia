import { Plus } from "lucide-react";
import * as m from "motion/react-m";
import { useTranslation } from "react-i18next";
import { Link, NavLink } from "react-router";
import { Logo } from "./Logo";
import { useSession } from "../../features/auth/session";
import { useHasNewNotifications } from "../../features/notifications/useHasNew";
import { spring } from "../../lib/motion";
import { navItems } from "./nav";

/** Navigation from 640px up: icons only, with labels from 1280px. */
export function Rail() {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const hasNew = useHasNewNotifications();
  const moderator = session?.user.role === "moderator" || session?.user.role === "admin";
  const visible = navItems.filter(
    (item) => (!("members" in item) || session?.profile) && (!("moderators" in item) || moderator),
  );
  return (
    <nav
      aria-label={t("nav.main")}
      className="sc-rail sticky top-0 hidden h-dvh w-(--rail-width) shrink-0 overflow-y-auto sm:flex xl:w-[220px]"
    >
      <Link to="/" className="mb-3 px-3 py-1" data-cursor="link">
        <Logo mark className="xl:hidden" />
        <Logo className="hidden xl:block" />
      </Link>
      {visible.map(({ key, to, icon: Icon }) => (
        <NavLink
          key={key}
          to={to}
          end={to === "/"}
          className="sc-rail-item shrink-0"
          title={t(`nav.${key}`)}
          data-cursor="link"
        >
          {({ isActive }) => (
            <>
              <span className="sc-rail-ico shrink-0">
                {/* One pill for the whole rail: it slides to the page you open. */}
                {isActive && <m.span layoutId="rail-pill" className="sc-pill" transition={spring.snappy} aria-hidden />}
                <Icon size={22} strokeWidth={1.75} aria-hidden />
                {key === "notifications" && hasNew && <span className="sc-dot" aria-hidden />}
              </span>
              <span className="sr-only xl:not-sr-only">{t(`nav.${key}`)}</span>
              {key === "notifications" && hasNew && <span className="sr-only">{t("nav.new")}</span>}
            </>
          )}
        </NavLink>
      ))}
      <Link
        to="/compose"
        className="sc-btn sc-btn-primary mt-3 shrink-0 px-0"
        title={t("nav.compose")}
        data-cursor="link"
      >
        <Plus className="xl:hidden" size={20} strokeWidth={1.75} aria-hidden />
        <span className="sr-only xl:not-sr-only">{t("nav.post")}</span>
      </Link>
    </nav>
  );
}
