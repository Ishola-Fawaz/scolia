import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { RollingNumber } from "../components/ui/RollingNumber";
import type { Post } from "../features/posts/types";
import type { Answer, QuestionDetail } from "../features/questions/types";
import { initScoliaCursor } from "../lib/cursor.js";
import { mockApi, openAt } from "../test-utils";

// Part 2 of the motion work (DESIGN_SYSTEM.md, Moments, Sheets and Large titles). Animations
// finish at once in tests, so these check what's put on the page, not how it moves.

const profile = { username: "ada", display_name: "Ada Obi", bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" };
const session = { user: { id: "1", email: "ada@example.com", email_verified: true, role: "member" }, profile, csrf_token: "csrf" };
const now = new Date().toISOString();

function makePost(id: string, over: Partial<Post> = {}): Post {
  return {
    id,
    author: { username: "bea", display_name: "Bea" },
    community: null,
    status: "published",
    body: "Why is the sky blue?",
    body_html: "<p>Why is the sky blue?</p>",
    created_at: now,
    edited_at: null,
    comment_count: 2,
    insightful_count: 4,
    viewer: { insightful: false, bookmarked: false, own: false },
    ...over,
  };
}

function makeAnswer(id: string, over: Partial<Answer> = {}): Answer {
  return {
    id,
    question_id: "q1",
    author: { username: "cyd", display_name: "Cyd" },
    status: "published",
    body: "Statistics.",
    body_html: "<p>Statistics.</p>",
    score: 0,
    accepted: false,
    created_at: now,
    edited_at: null,
    viewer: { vote: 0, own: false },
    ...over,
  };
}

function makeQuestion(over: Partial<QuestionDetail> = {}): QuestionDetail {
  return {
    id: "q1",
    title: "Why does entropy always increase?",
    author: { username: "ada", display_name: "Ada" },
    community: null,
    status: "published",
    body: "In closed systems.",
    body_html: "<p>In closed systems.</p>",
    score: 9,
    answer_count: 1,
    accepted_answer_id: null,
    created_at: now,
    edited_at: null,
    viewer: { vote: 0, own: false },
    answers: [makeAnswer("a1")],
    ...over,
  };
}

/** A member's feed with one post by someone else. */
function feedWith(post: Post) {
  return mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path.startsWith("/feed")) return { body: { items: [post], next_cursor: null } };
    if (method === "PUT" && path === `/posts/${post.id}/reaction`) return { body: { insightful: true, insightful_count: 5 } };
    if (method === "PUT" && path === `/posts/${post.id}/bookmark`) return { status: 204 };
  });
}

/** jsdom has no media queries: answer each query with `matching`. */
function media(matching: (query: string) => boolean) {
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({
      matches: matching(query),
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

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

test("Insightful pops with a burst, and its count rolls to the new number", async () => {
  feedWith(makePost("p1"));
  openAt("/");
  const button = await screen.findByRole("button", { name: "Insightful, 4" });
  expect(button.querySelector(".sc-burst")).toBeNull();
  expect(button.querySelector(".sc-pop")).toBeNull();

  fireEvent.click(button);
  const pressed = await screen.findByRole("button", { name: "Insightful, 5" });
  expect(pressed.querySelectorAll(".sc-burst i")).toHaveLength(8);
  expect(pressed.querySelector("svg.sc-pop")).not.toBeNull();
  await waitFor(() => expect(pressed.querySelector(".sc-roll")).toHaveTextContent(/^5$/));
});

test("a bookmark pops too, but turning it off doesn't", async () => {
  feedWith(makePost("p1"));
  openAt("/");
  fireEvent.click(await screen.findByRole("button", { name: "Bookmark" }));
  const saved = await screen.findByRole("button", { name: "Remove bookmark" });
  expect(saved.querySelectorAll(".sc-burst i")).toHaveLength(8);
});

test("with reduced motion there's no burst", async () => {
  media((query) => query.includes("prefers-reduced-motion: reduce"));
  feedWith(makePost("p1"));
  openAt("/");
  fireEvent.click(await screen.findByRole("button", { name: "Insightful, 4" }));
  const pressed = await screen.findByRole("button", { name: "Insightful, 5" });
  expect(pressed.querySelector(".sc-burst")).toBeNull();
});

test("a rolling number shows each place's new digit and its sign", async () => {
  const { container, rerender } = render(<RollingNumber value={9} />);
  expect(container).toHaveTextContent(/^9$/);
  rerender(<RollingNumber value={10} />);
  await waitFor(() => expect(container).toHaveTextContent(/^10$/));
  expect(container.querySelectorAll(".sc-roll-place")).toHaveLength(2);
  rerender(<RollingNumber value={-2} />);
  await waitFor(() => expect(container).toHaveTextContent(/^-2$/));
  // Screen readers get the number from the element around it.
  expect(container.firstElementChild).toHaveAttribute("aria-hidden", "true");
});

test("a vote's score rolls, and screen readers still hear the new score", async () => {
  mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path === "/questions/q1") return { body: makeQuestion() };
    if (method === "PUT" && path === "/questions/q1/vote") return { body: { score: 10, vote: 1 } };
  });
  openAt("/q/q1");
  const question = await screen.findByRole("article", { name: "Why does entropy always increase?" });
  fireEvent.click(within(question).getByRole("button", { name: "Vote up" }));
  const score = await within(question).findByLabelText("Score 10");
  await waitFor(() => expect(score.querySelector(".sc-roll")).toHaveTextContent(/^10$/));
  expect(score).toHaveAttribute("aria-live", "polite");
  expect(score.querySelector(".sr-only")).toHaveTextContent(/^10$/);
});

test("an accepted answer's check draws itself only when it's accepted while you watch", async () => {
  const own = { vote: 0 as const, own: true };
  mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path === "/questions/q1") return { body: makeQuestion({ viewer: own, answers: [makeAnswer("a1"), makeAnswer("a2", { accepted: false })] }) };
    if (method === "PUT" && path === "/questions/q1/accepted") {
      return { body: makeQuestion({ viewer: own, accepted_answer_id: "a1", answers: [makeAnswer("a1", { accepted: true }), makeAnswer("a2")] }) };
    }
  });
  openAt("/q/q1");
  fireEvent.click((await screen.findAllByRole("button", { name: "Accept this answer" }))[0]!);
  const badge = await screen.findByText("Accepted");
  expect(badge).toHaveClass("sc-pop");
  expect(badge.querySelector("path")).toHaveClass("sc-draw");
});

test("an answer that was already accepted shows its check as it is", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path === "/questions/q1") return { body: makeQuestion({ accepted_answer_id: "a1", answers: [makeAnswer("a1", { accepted: true })] }) };
  });
  openAt("/q/q1");
  const badge = await screen.findByText("Accepted");
  expect(badge).not.toHaveClass("sc-pop");
  expect(badge.querySelector("path")).not.toHaveClass("sc-draw");
});

function bea(following: boolean) {
  return {
    username: "bea",
    display_name: "Bea",
    bio: null,
    institution: null,
    interests: [],
    joined_at: "2026-12-01T00:00:00Z",
    follower_count: following ? 1 : 0,
    following_count: 0,
    reputation: 0,
    viewer: { following, blocked: false },
  };
}

test("Follow turns into Following at once, before the server answers", async () => {
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  let following = false;
  mockApi(async (method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path === "/profiles/bea") return { body: bea(following) };
    if (path.startsWith("/profiles/bea/posts")) return { body: { items: [], next_cursor: null } };
    if (path.startsWith("/feed")) return { body: { items: [], next_cursor: null } };
    if (method === "POST" && path === "/profiles/bea/follow") {
      await held;
      following = true;
      return { status: 204 };
    }
  });
  openAt("/u/bea");
  fireEvent.click(await screen.findByRole("button", { name: "Follow" }));
  const button = await screen.findByRole("button", { name: "Following" });
  expect(button).toHaveAttribute("aria-pressed", "true");
  expect(button).not.toBeDisabled();
  expect(button).toHaveClass("sc-morph");
  release();
  await waitFor(() => expect(screen.getByRole("button", { name: "Following" })).toHaveAttribute("aria-pressed", "true"));
});

test("if following fails, the button goes back to Follow", async () => {
  mockApi((method, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path === "/profiles/bea") return { body: bea(false) };
    if (path.startsWith("/profiles/bea/posts")) return { body: { items: [], next_cursor: null } };
    if (method === "POST" && path === "/profiles/bea/follow") {
      return { status: 429, body: { error: { code: "rate_limited", message: "Slow down", fields: {} } } };
    }
  });
  openAt("/u/bea");
  fireEvent.click(await screen.findByRole("button", { name: "Follow" }));
  expect(await screen.findByText("Slow down")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Follow" })).toHaveAttribute("aria-pressed", "false");
});

test("on a phone a dialog is a sheet with a handle; on a desktop it isn't", async () => {
  media((query) => query === "(max-width: 639.98px)");
  feedWith(makePost("p1", { viewer: { insightful: false, bookmarked: false, own: true } }));
  const view = openAt("/");
  fireEvent.click(await screen.findByRole("button", { name: "More options" }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Delete" }));
  const sheet = await screen.findByRole("dialog", { name: "Delete this post?" });
  expect(sheet).toHaveClass("sc-sheet");
  expect(sheet.querySelector(".sc-sheet-handle")).not.toBeNull();
  // It's in <body>, outside the page, so nothing on the page can shift or clip it.
  expect(view.state.location.pathname).toBe("/");
  expect(sheet.closest("main")).toBeNull();
  fireEvent.keyDown(document, { key: "Escape" });
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});

test("on a desktop the dialog keeps its card", async () => {
  feedWith(makePost("p1", { viewer: { insightful: false, bookmarked: false, own: true } }));
  openAt("/");
  fireEvent.click(await screen.findByRole("button", { name: "More options" }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Delete" }));
  const dialog = await screen.findByRole("dialog", { name: "Delete this post?" });
  expect(dialog).toHaveClass("sc-dialog");
  expect(dialog.querySelector(".sc-sheet-handle")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});

test("a page's large title is offered to the top bar, and a page without one leaves it empty", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/notifications/status") return { body: { new: false } };
    if (path.startsWith("/feed")) return { body: { items: [], next_cursor: null } };
    if (path.startsWith("/questions")) return { body: { items: [], next_cursor: null } };
  });
  openAt("/");
  const bar = document.querySelector("header.sc-bar")!;
  await screen.findByRole("tab", { name: "For you" });
  expect(bar.querySelector(".sc-bar-title")).toBeNull();

  fireEvent.click(screen.getAllByRole("link", { name: "Questions" })[0]!);
  const title = await screen.findByRole("heading", { level: 1, name: "Questions" });
  expect(title).toHaveClass("sc-large-title");
  await waitFor(() => expect(bar.querySelector(".sc-bar-title")).toHaveTextContent("Questions"));
  // Screen readers already have the page's own title.
  expect(bar.querySelector(".sc-bar-title")).toHaveAttribute("aria-hidden", "true");
});

test("the cursor's ring follows the pointer on a spring: a touch past it, then exactly on it", () => {
  media((query) => query === "(pointer: fine)");
  let time = 0;
  const frames: FrameRequestCallback[] = [];
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => frames.push(callback));
  vi.stubGlobal("cancelAnimationFrame", () => {});
  vi.spyOn(performance, "now").mockImplementation(() => time);
  const stop = initScoliaCursor();
  const ring = document.querySelector<HTMLElement>(".sc-cursor-ring")!;
  const ringX = () => Number(/translate\(([-\d.]+)px/.exec(ring.style.transform)![1]);
  const run = () => {
    const seen: number[] = [];
    for (let i = 0; i < 200 && frames.length; i++) {
      time += 16;
      frames.shift()!(time);
      seen.push(ringX());
    }
    return seen;
  };

  window.dispatchEvent(new MouseEvent("pointermove", { clientX: 10, clientY: 10 }));
  expect(ringX()).toBe(10); // It appears at the pointer, not flying in from a corner.
  run();
  window.dispatchEvent(new MouseEvent("pointermove", { clientX: 110, clientY: 10 }));
  const seen = run();
  expect(Math.max(...seen)).toBeGreaterThan(110);
  expect(Math.max(...seen)).toBeLessThan(115);
  expect(seen.at(-1)).toBe(110);
  expect(frames).toHaveLength(0); // and then it stops asking for frames
  stop();
});
