import * as m from "motion/react-m";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useArrive } from "../../lib/motion";
import { JoinButton } from "./JoinButton";
import type { Community } from "./types";

/** One community in a list. It rises in with the others (lib/motion.ts, arrive). */
export function CommunityRow({ community: c, className = "", index = 0 }: { community: Community; className?: string; index?: number }) {
  const arrive = useArrive();
  const { t } = useTranslation();
  return (
    <m.li className={`flex items-center gap-3 border-b border-line py-3 ${className}`} {...arrive(index)}>
      <span className="sc-avatar sc-avatar-community" aria-hidden>
        {c.symbol}
      </span>
      <div className="min-w-0 flex-1">
        <Link className="sc-name hover:underline" to={`/c/${c.slug}`}>
          {c.name}
        </Link>
        <p className="text-meta truncate text-ink-muted">
          {t("communities.members", { count: c.member_count })}
          {c.description && ` · ${c.description}`}
        </p>
      </div>
      <JoinButton community={c} />
    </m.li>
  );
}
