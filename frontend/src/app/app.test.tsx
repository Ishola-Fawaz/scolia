import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../test-utils";

beforeEach(() => {
  mockApi((method, path) => {
    if (method === "GET" && path === "/auth/session") return signedOut;
    if (path.startsWith("/feed")) return { body: { items: [], next_cursor: null } };
    if (path.startsWith("/questions")) return { body: { items: [], next_cursor: null } };
  });
});

test("navigation opens a page and marks it as current", async () => {
  openAt("/");
  const rail = screen.getAllByRole("navigation", { name: "Main" })[0]!;
  fireEvent.click(within(rail).getByRole("link", { name: "Questions" }));
  expect(await screen.findByRole("heading", { name: "Questions" })).toBeInTheDocument();
  expect(within(rail).getByRole("link", { name: "Questions" })).toHaveAttribute("aria-current", "page");
  // The tab title follows the page, and focus moves to the new page's content.
  await waitFor(() => expect(document.title).toBe("Questions · Scolia"));
  expect(document.activeElement).toBe(screen.getByRole("main"));
});

test("unknown addresses show the not-found page", () => {
  openAt("/nowhere");
  expect(screen.getByRole("heading", { name: "Page not found" })).toBeInTheDocument();
});

test("the theme choice is applied and saved, and System clears it", () => {
  openAt("/");
  fireEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(localStorage.getItem("scolia-theme")).toBe("dark");
  fireEvent.click(screen.getByRole("button", { name: "System" }));
  expect(document.documentElement.dataset.theme).toBeUndefined();
  expect(localStorage.getItem("scolia-theme")).toBeNull();
});

test("signed-out visitors see sign-in and join links", async () => {
  openAt("/");
  const header = await screen.findByRole("banner");
  expect(await within(header).findByRole("link", { name: "Join" })).toHaveAttribute("href", "/join");
  expect(within(header).getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/sign-in");
});
