import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";
import type { Post } from "./types";

const profile = { username: "ada", display_name: "Ada Obi", bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" };
const session = { user: { id: "1", email: "ada@example.com", email_verified: true, role: "member" }, profile, csrf_token: "csrf" };

function makePost(id: string, over: Partial<Post> = {}): Post {
  return {
    id,
    author: { username: "bea", display_name: "Bea" },
    community: null,
    status: "published",
    body: "Why is the sky blue?",
    body_html: "<p>Why is the sky blue?</p>",
    created_at: new Date().toISOString(),
    edited_at: null,
    comment_count: 2,
    insightful_count: 4,
    viewer: { insightful: false, bookmarked: false, own: false },
    ...over,
  };
}

test("signed-out visitors can read the feed but not react", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/feed?tab=for_you") return { body: { items: [makePost("p1")], next_cursor: null } };
  });
  openAt("/");
  expect(await screen.findByText("Why is the sky blue?")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Insightful, 4" })).toBeDisabled();
  expect(screen.queryByRole("tab", { name: "Following" })).not.toBeInTheDocument();
  expect(screen.queryByRole("textbox", { name: "Write a post" })).not.toBeInTheDocument();
});

test("posting adds to the feed and clears the draft", async () => {
  let posted = false;
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (method === "POST" && path === "/posts") {
      posted = true;
      return { status: 201, body: makePost("new", { author: { username: "ada", display_name: "Ada Obi" }, body: "Hello", body_html: "<p>Hello</p>" }) };
    }
    if (path.startsWith("/feed")) {
      const items = posted ? [makePost("new", { body_html: "<p>Hello</p>", author: { username: "ada", display_name: "Ada Obi" } })] : [];
      return { body: { items, next_cursor: null } };
    }
  });
  openAt("/");
  const box = await screen.findByRole("textbox", { name: "Write a post" });
  const button = screen.getByRole("button", { name: "Post" });
  expect(button).toBeDisabled();
  fireEvent.change(box, { target: { value: "Hello" } });
  expect(localStorage.getItem("scolia-draft")).toBe("Hello");
  fireEvent.click(button);

  expect(await screen.findByText("Hello", { selector: "p" })).toBeInTheDocument();
  expect(box).toHaveValue("");
  expect(localStorage.getItem("scolia-draft")).toBeNull();
  expect(calls.find((c) => c.method === "POST")?.headers["X-CSRF-Token"]).toBe("csrf");
});

test("the counter warns past the limit and blocks posting", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session };
    if (path.startsWith("/feed")) return { body: { items: [], next_cursor: null } };
  });
  openAt("/");
  fireEvent.change(await screen.findByRole("textbox", { name: "Write a post" }), { target: { value: "x".repeat(2001) } });
  expect(screen.getByText("2001 / 2000")).toHaveClass("text-danger");
  expect(screen.getByRole("button", { name: "Post" })).toBeDisabled();
});

test("Insightful updates at once and keeps the server's count", async () => {
  mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path.startsWith("/feed")) return { body: { items: [makePost("p1")], next_cursor: null } };
    if (method === "PUT" && path === "/posts/p1/reaction") return { body: { insightful: true, insightful_count: 5 } };
  });
  openAt("/");
  fireEvent.click(await screen.findByRole("button", { name: "Insightful, 4" }));
  const pressed = await screen.findByRole("button", { name: "Insightful, 5" });
  expect(pressed).toHaveAttribute("aria-pressed", "true");
});

test("Show more loads the next page", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/feed?tab=latest") return { body: { items: [makePost("p1", { body_html: "<p>First page</p>" })], next_cursor: "c1" } };
    if (path === "/feed?tab=latest&cursor=c1") return { body: { items: [makePost("p2", { body_html: "<p>Second page</p>" })], next_cursor: null } };
  });
  openAt("/?tab=latest");
  fireEvent.click(await screen.findByRole("button", { name: "Show more" }));
  expect(await screen.findByText("Second page")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Show more" })).not.toBeInTheDocument();
});

test("a post page shows threaded replies and placeholders", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/posts/p1") return { body: makePost("p1") };
    if (path === "/posts/p1/comments")
      return {
        body: [
          { id: "c1", post_id: "p1", parent_id: null, depth: 0, author: null, status: "deleted", body: "", body_html: "", created_at: new Date().toISOString(), edited_at: null, own: false },
          { id: "c2", post_id: "p1", parent_id: "c1", depth: 1, author: { username: "cal", display_name: null }, status: "published", body: "Rayleigh scattering", body_html: "<p>Rayleigh scattering</p>", created_at: new Date().toISOString(), edited_at: null, own: false },
        ],
      };
  });
  openAt("/p/p1");
  expect(await screen.findByText("This reply was deleted.")).toBeInTheDocument();
  expect(screen.getByText("Rayleigh scattering")).toBeInTheDocument();
  expect(screen.getByRole("textbox", { name: "Write a reply" })).toBeInTheDocument();
});

test("opening a post from the feed shows it at once, then refreshes it", async () => {
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  const calls = mockApi(async (_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/feed?tab=for_you") return { body: { items: [makePost("p1")], next_cursor: null } };
    if (path === "/posts/p1") {
      await held;
      return { body: makePost("p1", { insightful_count: 9 }) };
    }
    if (path === "/posts/p1/comments") return { body: [] };
  });
  openAt("/");
  fireEvent.click(await screen.findByRole("link", { name: "2 replies" }));
  // The page has the post, as the feed showed it, while its own request is still out.
  expect(await screen.findByRole("heading", { name: "Post by Bea" })).toBeInTheDocument();
  expect(screen.getByText("Why is the sky blue?")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Insightful, 4" })).toBeInTheDocument();
  await waitFor(() => expect(calls.some((c) => c.path === "/posts/p1")).toBe(true));
  // Then the fresh copy replaces it.
  release();
  expect(await screen.findByRole("button", { name: "Insightful, 9" })).toBeInTheDocument();
});

test("reporting a post sends the reason", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/posts/p1") return { body: makePost("p1") };
    if (path === "/posts/p1/comments") return { body: [] };
    if (method === "POST" && path === "/reports") return { status: 202, body: { message: "ok" } };
  });
  openAt("/p/p1");
  const article = await screen.findByRole("article");
  fireEvent.click(within(article).getByRole("button", { name: "More options" }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Report" }));
  const dialog = screen.getByRole("dialog", { name: "Report post" });
  fireEvent.click(within(dialog).getByLabelText("Spam or advertising"));
  fireEvent.click(within(dialog).getByRole("button", { name: "Send report" }));
  expect(await within(dialog).findByText(/A moderator will review it/)).toBeInTheDocument();
  expect(calls.find((c) => c.path === "/reports")?.body).toMatchObject({ target_type: "post", target_id: "p1", reason: "spam" });
});

test("authors can delete their own post after confirming, and it folds away", async () => {
  let deleted = false;
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path.startsWith("/feed")) {
      const items = deleted ? [] : [makePost("p1", { viewer: { insightful: false, bookmarked: false, own: true } })];
      return { body: { items, next_cursor: null } };
    }
    if (method === "DELETE" && path === "/posts/p1") {
      deleted = true;
      return { status: 204 };
    }
  });
  openAt("/");
  fireEvent.click(await screen.findByRole("button", { name: "More options" }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Delete" }));
  fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Delete" }));
  await waitFor(() => expect(calls.some((c) => c.method === "DELETE")).toBe(true));
  await waitFor(() => expect(screen.queryByText("Why is the sky blue?")).not.toBeInTheDocument());
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});
