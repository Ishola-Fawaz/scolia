import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";
import { notificationLink } from "./NotificationsPage";
import type { Notification } from "./types";

const profile = { username: "ada", display_name: "Ada Obi", bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" };
const session = { user: { id: "1", email: "ada@example.com", email_verified: true, role: "member" }, profile, csrf_token: "csrf" };

function note(id: string, over: Partial<Notification> = {}): Notification {
  return {
    id,
    kind: "post_reply",
    created_at: new Date().toISOString(),
    read: false,
    actor: { username: "bea", display_name: "Bea Lee" },
    post_id: "p1",
    comment_id: "c1",
    question_id: null,
    answer_id: null,
    excerpt: "Have you read the second chapter?",
    ...over,
  };
}

test("the dot shows when there's something new, and reading the list clears it", async () => {
  let isNew = true;
  const newest = note("n1");
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/feed?tab=for_you") return { body: { items: [], next_cursor: null } };
    if (path === "/notifications/status") return { body: { new: isNew } };
    if (method === "GET" && path === "/notifications") {
      return { body: { items: [newest, note("n2", { kind: "follow", read: true, excerpt: null })], next_cursor: null } };
    }
    if (method === "POST" && path === "/notifications/read") {
      isNew = false;
      return { status: 204 };
    }
  });
  openAt("/");
  const rail = screen.getAllByRole("navigation", { name: "Main" })[0]!;
  const link = await within(rail).findByRole("link", { name: "Notifications, new" });
  // Phones get the same dot in the dock.
  const dock = screen.getAllByRole("navigation", { name: "Main" })[1]!;
  expect(within(dock).getByRole("link", { name: "Notifications, new" })).toBeInTheDocument();

  fireEvent.click(link);
  expect(await screen.findByRole("heading", { name: "Notifications" })).toBeInTheDocument();
  const [reply, follow] = await screen.findAllByRole("listitem");
  expect(reply).toHaveTextContent("Bea Lee replied to your post");
  expect(reply).toHaveTextContent("Have you read the second chapter?");
  expect(within(reply!).getByText("New")).toBeInTheDocument();
  expect(follow).toHaveTextContent("Bea Lee started following you");
  expect(within(follow!).queryByText("New")).not.toBeInTheDocument();

  await waitFor(() => expect(within(rail).getByRole("link", { name: "Notifications" })).toBeInTheDocument());
  const read = calls.filter((c) => c.path === "/notifications/read");
  expect(read).toHaveLength(1);
  expect(read[0]!.body).toEqual({ up_to: newest.created_at });
  expect(read[0]!.headers["X-CSRF-Token"]).toBe("csrf");
});

test("nothing new means no dot and no read request", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (method === "GET" && path === "/notifications") return { body: { items: [], next_cursor: null } };
  });
  openAt("/notifications");
  expect(await screen.findByText(/Nothing yet/)).toBeInTheDocument();
  const rail = screen.getAllByRole("navigation", { name: "Main" })[0]!;
  expect(within(rail).getByRole("link", { name: "Notifications" })).toBeInTheDocument();
  expect(calls.some((c) => c.path === "/notifications/read")).toBe(false);
});

test("each notification leads to what it's about", () => {
  expect(notificationLink(note("a"))).toBe("/p/p1#comment-c1");
  expect(
    notificationLink(note("b", { kind: "answer", post_id: null, comment_id: null, question_id: "q1", answer_id: "a1" })),
  ).toBe("/q/q1#answer-a1");
  expect(notificationLink(note("c", { kind: "follow", post_id: null, comment_id: null }))).toBe("/u/bea");
});

test("settings save as soon as a box is changed", async () => {
  let saved: unknown = null;
  mockApi((method, path, body) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (method === "GET" && path === "/notifications") return { body: { items: [], next_cursor: null } };
    if (method === "GET" && path === "/notifications/preferences") {
      return { body: { replies: true, answers: true, accepted: true, follows: true } };
    }
    if (method === "PUT" && path === "/notifications/preferences") {
      saved = body;
      return { body };
    }
  });
  openAt("/notifications");
  fireEvent.click(await screen.findByRole("tab", { name: "Settings" }));
  const follows = await screen.findByRole("checkbox", { name: "New followers" });
  expect(follows).toBeChecked();
  fireEvent.click(follows);
  await waitFor(() => expect(saved).toEqual({ replies: true, answers: true, accepted: true, follows: false }));
  expect(await screen.findByText("Saved.")).toBeInTheDocument();
  expect(screen.getByRole("checkbox", { name: "New followers" })).not.toBeChecked();
});

test("signed-out visitors are sent to sign in, and get no dot", async () => {
  const calls = mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
  });
  openAt("/notifications");
  expect(await screen.findByRole("heading", { name: "Sign in to Scolia" })).toBeInTheDocument();
  expect(calls.some((c) => c.path.startsWith("/notifications"))).toBe(false);
});
