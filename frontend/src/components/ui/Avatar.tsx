/** Initials from the public name or username, never from private details. */
export function initials(name: string): string {
  const parts = name.replace(/_/g, " ").trim().split(/\s+/).filter(Boolean);
  const letters = parts.length > 1 ? parts[0]![0]! + parts[1]![0]! : (parts[0] ?? "?").slice(0, 2);
  return letters.toUpperCase();
}

export function Avatar({ name, size = "md", label }: { name: string; size?: "sm" | "md" | "lg"; label?: string }) {
  const sizeClass = size === "md" ? "" : `sc-avatar-${size}`;
  return label ? (
    <span className={`sc-avatar ${sizeClass}`} role="img" aria-label={label}>
      {initials(name)}
    </span>
  ) : (
    <span className={`sc-avatar ${sizeClass}`} aria-hidden>
      {initials(name)}
    </span>
  );
}
