import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { MotionGlobalConfig } from "motion/react";
import { afterEach } from "vitest";
import "./lib/i18n";

// jsdom has no layout, so scrolling does nothing.
window.scrollTo = (() => {}) as typeof window.scrollTo;

// Animations finish at once.
MotionGlobalConfig.skipAnimations = true;

afterEach(() => {
  cleanup();
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});
