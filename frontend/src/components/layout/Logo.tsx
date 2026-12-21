/** The horizontal lockup, or the mark alone, in the colour that suits the theme. */
export function Logo({ mark = false, className = "" }: { mark?: boolean; className?: string }) {
  const name = mark ? "scolia-mark" : "scolia-lockup";
  return (
    <span className={className}>
      <img className="logo-light h-7 w-auto" src={`/brand/${name}.svg`} alt="Scolia" />
      <img className="logo-dark h-7 w-auto" src={`/brand/${name}-white.svg`} alt="Scolia" />
    </span>
  );
}
