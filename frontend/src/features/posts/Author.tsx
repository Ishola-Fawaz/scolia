import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import type { Author } from "./types";

/** The name to show for an author. An erased account's is "Deleted account". */
export function useAuthorName(): (author: Author) => string {
  const { t } = useTranslation();
  return (author) => (author.deleted ? t("common.deletedAccount") : (author.display_name ?? author.username));
}

/** The author's name, linked to their profile, unless their account was erased. */
export function AuthorName({ author, className = "" }: { author: Author; className?: string }) {
  const name = useAuthorName()(author);
  if (author.deleted) return <span className={className}>{name}</span>;
  return (
    <Link className={`${className} hover:underline`} to={`/u/${author.username}`}>
      {name}
    </Link>
  );
}
