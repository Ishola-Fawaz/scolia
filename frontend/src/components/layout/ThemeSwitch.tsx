import { useState } from "react";
import { useTranslation } from "react-i18next";
import { getTheme, setTheme, type Theme } from "../../lib/theme";

const themes: Theme[] = ["light", "dark", "system"];

export function ThemeSwitch() {
  const { t } = useTranslation();
  const [current, setCurrent] = useState(getTheme);
  return (
    <div role="group" aria-label={t("theme.label")} className="flex gap-1">
      {themes.map((theme) => (
        <button
          key={theme}
          type="button"
          className="sc-chip"
          aria-pressed={current === theme}
          data-cursor="link"
          onClick={() => {
            setTheme(theme);
            setCurrent(theme);
          }}
        >
          {t(`theme.${theme}`)}
        </button>
      ))}
    </div>
  );
}
