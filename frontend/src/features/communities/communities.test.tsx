import { fireEvent, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt } from "../../test-utils";
import type { Community } from "./types";

const profile = { username: "bea", display_name: null, bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" };
const session = { user: { id: "1", email: "bea@example.com", email_verified: true, role: "member" }, profile, csrf_token: "csrf" };

function makeCommunity(member: boolean): Community {
  return {
    slug: "physics",
    name: "Physics",
    symbol: "P",
    description: "From classical mechanics to quantum fields.",
    rules: "",
    member_count: member ? 13 : 12,
    created_at: "2026-12-01T00:00:00Z",
    viewer: { member, role: member ? "member" : null },
  };
}

test("members can find and join a community", async () => {
  let joined = false;
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/communities") return { body: [makeCommunity(joined)] };
    if (method === "PUT" && path === "/communities/physics/membership") {
      joined = true;
      return { body: makeCommunity(true) };
    }
  });
  openAt("/communities");
  expect(await screen.findByRole("link", { name: "Physics" })).toHaveAttribute("href", "/c/physics");
  expect(screen.getByText(/12 members/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Join Physics" }));
  expect(await screen.findByText(/13 members/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Leave Physics" })).toHaveAttribute("aria-pressed", "true");
  expect(calls.some((c) => c.method === "PUT")).toBe(true);
});

test("a community page shows a join prompt to non-members and its posts", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/communities/physics") return { body: makeCommunity(false) };
    if (path === "/communities/physics/posts") return { body: { items: [], next_cursor: null } };
  });
  openAt("/c/physics");
  expect(await screen.findByRole("heading", { name: "Physics" })).toBeInTheDocument();
  expect(screen.getByText("Join this community to post and ask here.")).toBeInTheDocument();
  expect(await screen.findByText("No posts here yet.")).toBeInTheDocument();
  expect(screen.queryByRole("textbox", { name: "Write a post" })).not.toBeInTheDocument();
});
