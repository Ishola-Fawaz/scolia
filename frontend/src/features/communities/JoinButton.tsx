import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useSession } from "../auth/session";
import type { Community } from "./types";
import { useMembership } from "./useMembership";

export function JoinButton({ community }: { community: Community }) {
  const { t } = useTranslation();
  const { data: session } = useSession();
  const membership = useMembership(community.slug);
  const [hover, setHover] = useState(false);
  if (!session?.profile) {
    return (
      <Link className="sc-btn sc-btn-outline sc-btn-sm" to="/sign-in">
        {t("communities.join")}
      </Link>
    );
  }
  const member = community.viewer.member;
  return (
    <button
      className={`sc-btn sc-btn-sm ${member ? "sc-btn-outline" : "sc-btn-primary"}`}
      type="button"
      aria-pressed={member}
      aria-label={`${member ? t("communities.leave") : t("communities.join")} ${community.name}`}
      disabled={membership.isPending}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
      onClick={() => membership.mutate(!member)}
    >
      {member ? (hover ? t("communities.leave") : t("communities.joined")) : t("communities.join")}
    </button>
  );
}
