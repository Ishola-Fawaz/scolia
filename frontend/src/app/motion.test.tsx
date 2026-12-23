import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { cssTime } from "../lib/motion";
import { mockApi, openAt, signedOut } from "../test-utils";

// jsdom has no view transitions, Web Animations or media queries, so tests that need them
// put in stand-ins and take them away afterwards.
const root = document.documentElement;
type Stand = { animate?: unknown; startViewTransition?: unknown };

beforeEach(() => {
  mockApi((method, path) => {
    if (method === "GET" && path === "/auth/session") return signedOut;
    if (path.startsWith("/feed")) return { body: { items: [], next_cursor: null } };
    if (path.startsWith("/questions")) return { body: { items: [], next_cursor: null } };
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  delete (document as Stand).startViewTransition;
  delete (root as Stand).animate;
  root.classList.remove("sc-theme-reveal");
});

function fakeViewTransitions() {
  const start = vi.fn((update: () => void) => {
    update();
    return { ready: Promise.resolve(), finished: Promise.resolve(), updateCallbackDone: Promise.resolve(), skipTransition() {} };
  });
  Object.defineProperty(document, "startViewTransition", { value: start, configurable: true, writable: true });
  const animate = vi.fn();
  (root as Stand).animate = animate;
  return { start, animate };
}

function reduceMotion() {
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({
      matches: query.includes("prefers-reduced-motion: reduce"),
      media: query,
      onchange: null,
      addEventListener() {},
      removeEventListener() {},
      addListener() {},
      removeListener() {},
      dispatchEvent: () => false,
    })),
  );
}

test("the rail's pill moves to the page you open", async () => {
  openAt("/");
  const rail = screen.getAllByRole("navigation", { name: "Main" })[0]!;
  const home = within(rail).getByRole("link", { name: "Home" });
  const questions = within(rail).getByRole("link", { name: "Questions" });
  expect(home.querySelector(".sc-pill")).not.toBeNull();
  expect(questions.querySelector(".sc-pill")).toBeNull();

  fireEvent.click(questions);
  expect(await screen.findByRole("heading", { name: "Questions" })).toBeInTheDocument();
  expect(within(rail).getByRole("link", { name: "Questions" }).querySelector(".sc-pill")).not.toBeNull();
  expect(within(rail).getByRole("link", { name: "Home" }).querySelector(".sc-pill")).toBeNull();
  // One pill for the whole rail, which is what lets it slide.
  expect(rail.querySelectorAll(".sc-pill")).toHaveLength(1);
});

test("the selected tab carries the pill, and it follows your choice", async () => {
  openAt("/");
  const forYou = await screen.findByRole("tab", { name: "For you" });
  expect(forYou).toHaveAttribute("aria-selected", "true");
  expect(forYou.querySelector(".sc-tab-pill")).not.toBeNull();

  fireEvent.click(screen.getByRole("tab", { name: "Latest" }));
  await waitFor(() => expect(screen.getByRole("tab", { name: "Latest" })).toHaveAttribute("aria-selected", "true"));
  expect(screen.getByRole("tab", { name: "Latest" }).querySelector(".sc-tab-pill")).not.toBeNull();
  expect(screen.getByRole("tab", { name: "For you" }).querySelector(".sc-tab-pill")).toBeNull();
});

test("where the browser can, a new theme spreads out in a circle from the switch", async () => {
  const { start, animate } = fakeViewTransitions();
  openAt("/");
  fireEvent.click(screen.getByRole("button", { name: "Dark" }), { clientX: 120, clientY: 40, detail: 1 });

  expect(start).toHaveBeenCalledTimes(1);
  expect(root.dataset.theme).toBe("dark");
  expect(screen.getByRole("button", { name: "Dark" })).toHaveAttribute("aria-pressed", "true");
  await waitFor(() => expect(animate).toHaveBeenCalledTimes(1));
  const [keyframes, options] = animate.mock.calls[0]!;
  expect(keyframes.clipPath[0]).toBe("circle(0px at 120px 40px)");
  expect(options.pseudoElement).toBe("::view-transition-new(root)");
  expect(options.duration).toBe(500);
  await waitFor(() => expect(root.classList.contains("sc-theme-reveal")).toBe(false));

  // Choosing the theme that's already on does nothing.
  fireEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(start).toHaveBeenCalledTimes(1);
});

test("with reduced motion, the theme switches at once", () => {
  const { start } = fakeViewTransitions();
  reduceMotion();
  openAt("/");
  fireEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(start).not.toHaveBeenCalled();
  expect(root.dataset.theme).toBe("dark");
  expect(localStorage.getItem("scolia-theme")).toBe("dark");
});

test("CSS times come out in milliseconds, as tokens.css writes them and as the built CSS does", () => {
  expect(cssTime("500ms")).toBe(500);
  expect(cssTime(".5s")).toBe(500);
  expect(cssTime(" 0.42s ")).toBe(420);
  expect(cssTime("")).toBeNaN();
});

test("without view transitions, the theme still changes", () => {
  openAt("/");
  fireEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(root.dataset.theme).toBe("dark");
  expect(root.classList.contains("sc-theme-reveal")).toBe(false);
});
