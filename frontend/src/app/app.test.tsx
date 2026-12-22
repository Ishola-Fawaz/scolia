import { fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../test-utils";

beforeEach(() => {
  mockApi((method, path) => (method === "GET" && path === "/auth/session" ? signedOut : undefined));
});

test("navigation opens a page and marks it as current", async () => {
  openAt("/");
  const rail = screen.getAllByRole("navigation", { name: "Main" })[0]!;
  fireEvent.click(within(rail).getByRole("link", { name: "Questions" }));
  expect(await screen.findByRole("heading", { name: "Questions" })).toBeInTheDocument();
  expect(within(rail).getByRole("link", { name: "Questions" })).toHaveAttribute("aria-current", "page");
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
  expect(await screen.findByRole("link", { name: "Join" })).toHaveAttribute("href", "/join");
  expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/sign-in");
});
