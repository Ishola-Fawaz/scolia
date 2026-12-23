import { Plus } from "lucide-react";
import * as m from "motion/react-m";
import { useTranslation } from "react-i18next";
import { Link, NavLink } from "react-router";
import { useHasNewNotifications } from "../../features/notifications/useHasNew";
import { spring } from "../../lib/motion";
import { navItems } from "./nav";

/** Phone navigation: a floating tray with a separate compose button. */
export function Dock() {
  const { t } = useTranslation();
  const hasNew = useHasNewNotifications();
  return (
    <nav
      aria-label={t("nav.main")}
      className="fixed inset-x-0 bottom-[calc(16px+env(safe-area-inset-bottom))] z-10 flex justify-center sm:hidden"
    >
      <div className="sc-dock">
        <div className="sc-dock-tray">
          {navItems
            .filter((item) => item.dock)
            .map(({ key, to, icon: Icon }) => {
              const dot = key === "notifications" && hasNew;
              return (
                <NavLink
                  key={key}
                  to={to}
                  end={to === "/"}
                  className="sc-dock-item"
                  aria-label={dot ? t("nav.withNew", { label: t(`nav.${key}`) }) : t(`nav.${key}`)}
                >
                  {({ isActive }) => (
                    <>
                      {isActive && <m.span layoutId="dock-pill" className="sc-pill" transition={spring.snappy} aria-hidden />}
                      <Icon size={22} strokeWidth={1.75} aria-hidden />
                      {dot && <span className="sc-dot" aria-hidden />}
                    </>
                  )}
                </NavLink>
              );
            })}
        </div>
        <Link to="/compose" className="sc-dock-compose" aria-label={t("nav.compose")}>
          <Plus size={22} strokeWidth={1.75} aria-hidden />
        </Link>
      </div>
    </nav>
  );
}
