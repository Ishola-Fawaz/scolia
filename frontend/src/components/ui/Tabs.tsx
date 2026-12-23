import { LayoutGroup } from "motion/react";
import * as m from "motion/react-m";
import { useId, type KeyboardEvent } from "react";
import { spring } from "../../lib/motion";

/**
 * Pill tabs (design system .sc-tabs) with arrow-key movement, as in the WAI-ARIA tabs
 * pattern. The selected pill slides to the tab you choose.
 */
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
  // Each set of tabs has its own pill, even when two are on one page.
  const group = useId();
  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, tab: T) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const index = (tabs.indexOf(tab) + step + tabs.length) % tabs.length;
    onChange(tabs[index]!);
    (event.currentTarget.parentElement?.children[index] as HTMLElement | undefined)?.focus();
  }
  return (
    <LayoutGroup id={group}>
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
            {value === tab && <m.span layoutId="pill" className="sc-tab-pill" transition={spring.snappy} aria-hidden />}
            <span className="sc-tab-label">{render(tab)}</span>
          </button>
        ))}
      </div>
    </LayoutGroup>
  );
}
