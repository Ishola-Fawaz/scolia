import { fireEvent, render, screen, within } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { expect, test } from "vitest";
import { Providers } from "./providers";
import { routes } from "./router";

function open(path: string) {
  render(
    <Providers>
      <RouterProvider router={createMemoryRouter(routes, { initialEntries: [path] })} />
    </Providers>,
  );
}

test("navigation opens a page and marks it as current", async () => {
  open("/");
  const rail = screen.getAllByRole("navigation", { name: "Main" })[0]!;
  fireEvent.click(within(rail).getByRole("link", { name: "Questions" }));
  expect(await screen.findByRole("heading", { name: "Questions" })).toBeInTheDocument();
  expect(within(rail).getByRole("link", { name: "Questions" })).toHaveAttribute("aria-current", "page");
});

test("unknown addresses show the not-found page", () => {
  open("/nowhere");
  expect(screen.getByRole("heading", { name: "Page not found" })).toBeInTheDocument();
});

test("the theme choice is applied and saved, and System clears it", () => {
  open("/");
  fireEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(localStorage.getItem("scolia-theme")).toBe("dark");
  fireEvent.click(screen.getByRole("button", { name: "System" }));
  expect(document.documentElement.dataset.theme).toBeUndefined();
  expect(localStorage.getItem("scolia-theme")).toBeNull();
});
