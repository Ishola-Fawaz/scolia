import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { JoinButton } from "./JoinButton";
import type { Community } from "./types";

export function CommunityRow({ community: c, className = "" }: { community: Community; className?: string }) {
  const { t } = useTranslation();
  return (
    <li className={`flex items-center gap-3 border-b border-line py-3 ${className}`}>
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
    </li>
  );
}
