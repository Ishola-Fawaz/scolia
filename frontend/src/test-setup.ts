import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { MotionGlobalConfig } from "motion/react";
import { afterEach } from "vitest";
import "./lib/i18n";

// jsdom has no layout, so scrolling does nothing.
window.scrollTo = (() => {}) as typeof window.scrollTo;

// Waits for the page give up after 3 seconds, not 1: on a busy machine a first render or a
// page change can take longer, and failing then says nothing about the app.
configure({ asyncUtilTimeout: 3000 });

// Animations finish at once.
MotionGlobalConfig.skipAnimations = true;

afterEach(() => {
  cleanup();
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});
