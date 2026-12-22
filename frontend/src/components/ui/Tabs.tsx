import type { KeyboardEvent } from "react";

/** Pill tabs (design system .sc-tabs) with arrow-key movement, as in the WAI-ARIA tabs pattern. */
export function Tabs<T extends string>({
  tabs,
  value,
  onChange,
  label,
  render,
}: {
  tabs: readonly T[];
  value: T;
  onChange: (tab: T) => void;
  label: string;
  render: (tab: T) => string;
}) {
  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, tab: T) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const index = (tabs.indexOf(tab) + step + tabs.length) % tabs.length;
    onChange(tabs[index]!);
    (event.currentTarget.parentElement?.children[index] as HTMLElement | undefined)?.focus();
  }
  return (
    <div className="sc-tabs" role="tablist" aria-label={label}>
      {tabs.map((tab) => (
        <button
          key={tab}
          className="sc-tab"
          role="tab"
          type="button"
          aria-selected={value === tab}
          tabIndex={value === tab ? 0 : -1}
          onClick={() => onChange(tab)}
          onKeyDown={(event) => onKeyDown(event, tab)}
        >
          {render(tab)}
        </button>
      ))}
    </div>
  );
}
