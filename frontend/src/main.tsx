import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app/App";
import { warmFonts } from "./lib/fonts";
import "./lib/i18n";
import { getTheme, setTheme } from "./lib/theme";
import "./styles/scolia.css";

setTheme(getTheme());
window.addEventListener("load", warmFonts, { once: true });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
