import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt } from "../../test-utils";
import { notificationLink } from "../notifications/NotificationsPage";
import type { Notification } from "../notifications/types";
import type { Post } from "../posts/types";
import type { AppealQueueItem, Decision, LogEntry, Report } from "./types";

const profile = (username: string) => ({ username, display_name: null, bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" });
const sessionFor = (username: string, role = "member") => ({
  user: { id: username, email: `${username}@example.com`, email_verified: true, role },
  profile: profile(username),
  csrf_token: "csrf",
});
const now = new Date().toISOString();

function makeDecision(over: Partial<Decision> = {}): Decision {
  return {
    id: "d1",
    action: "remove",
    target_type: "post",
    excerpt: "Buy my essay service",
    note: "Advertising isn't allowed.",
    community: null,
    created_at: now,
    can_appeal: true,
    appeal: null,
    ...over,
  };
}

test("a moderation notice is from no one by name and leads to the decision", () => {
  const notice: Notification = {
    id: "n1",
    kind: "content_removed",
    created_at: now,
    read: false,
    actor: null,
    post_id: null,
    comment_id: null,
    question_id: null,
    answer_id: null,
    excerpt: null,
    action_id: "d1",
    target_type: "post",
  };
  expect(notificationLink(notice)).toBe("/decisions/d1");
  expect(notificationLink({ ...notice, kind: "appeal_overturned" })).toBe("/decisions/d1");
});

test("the member sees why their post was removed and can appeal once", async () => {
  const calls = mockApi((method, path, body) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (method === "GET" && path === "/decisions/d1") return { body: makeDecision() };
    if (method === "POST" && path === "/decisions/d1/appeal") {
      const reason = (body as { reason: string }).reason;
      return {
        status: 201,
        body: makeDecision({ can_appeal: false, appeal: { status: "open", reason, created_at: now, decision_note: null, decided_at: null } }),
      };
    }
  });
  openAt("/decisions/d1");
  expect(await screen.findByRole("heading", { name: "Your post was removed" })).toBeInTheDocument();
  expect(screen.getByText("Buy my essay service")).toBeInTheDocument();
  expect(screen.getByText("Advertising isn't allowed.")).toBeInTheDocument();
  expect(screen.getByText(/Decided by Scolia's moderators/)).toBeInTheDocument();

  const send = screen.getByRole("button", { name: "Send appeal" });
  const reason = screen.getByRole("textbox", { name: "Why should this be looked at again?" });
  fireEvent.change(reason, { target: { value: "Too short" } });
  expect(send).toBeDisabled(); // At least 10 characters, not counting spaces at the ends.
  fireEvent.change(reason, { target: { value: "It was a study guide I wrote, not an advert." } });
  fireEvent.click(send);
  expect(await screen.findByText(/Waiting for review/)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Send appeal" })).not.toBeInTheDocument();
  const appeal = calls.find((c) => c.method === "POST");
  expect(appeal?.body).toEqual({ reason: "It was a study guide I wrote, not an advert." });
  expect(appeal?.headers["X-CSRF-Token"]).toBe("csrf");
});

test("a decided appeal shows its outcome, and a lifted decision can't be appealed", async () => {
  let decision = makeDecision({
    can_appeal: false,
    community: "Physics",
    appeal: { status: "overturned", reason: "It was on topic.", created_at: now, decision_note: "Fair point.", decided_at: now },
  });
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/decisions/d1") return { body: decision };
  });
  openAt("/decisions/d1");
  expect(await screen.findByText("Reviewed: the decision was reversed.")).toBeInTheDocument();
  expect(screen.getByText("Fair point.")).toBeInTheDocument();
  expect(screen.getByText(/Decided by the moderators of Physics/)).toBeInTheDocument();

  decision = makeDecision({ can_appeal: false, action: "suspend", target_type: "user", excerpt: null });
  openAt("/decisions/d1");
  expect(await screen.findByRole("heading", { name: "Your account was suspended" })).toBeInTheDocument();
  expect(screen.getByText("This decision no longer applies.")).toBeInTheDocument();
});

function makeReport(over: Partial<Report> = {}): Report {
  return {
    id: "r1",
    target_type: "user",
    target_id: "u1",
    reason: "underage",
    details: "Says they're 13 in their bio.",
    created_at: now,
    reporter: "bea",
    target_author: "kid",
    target_excerpt: "Year 8 student",
    target_status: "active",
    post_id: null,
    question_id: null,
    open_reports_on_target: 1,
    ...over,
  };
}

test("an account reported as under 16 is closed, with a note", async () => {
  let reports = [makeReport()];
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("mod", "moderator") };
    if (method === "GET" && path === "/moderation/reports") return { body: reports };
    if (method === "POST" && path === "/moderation/reports/r1/resolve") {
      reports = [];
      return { status: 204 };
    }
  });
  openAt("/moderation");
  expect(await screen.findByText(/Under 16, too young for Scolia/)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Suspend account" })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Close account" }));
  const dialog = await screen.findByRole("dialog", { name: "Close this account?" });
  expect(dialog).toHaveTextContent(/erased at once/);
  fireEvent.change(within(dialog).getByRole("textbox", { name: "Note for the member (optional)" }), {
    target: { value: "  You must be 16 or older.  " },
  });
  fireEvent.click(within(dialog).getByRole("button", { name: "Close account" }));
  expect(await screen.findByText("No open reports.")).toBeInTheDocument();
  expect(calls.find((c) => c.method === "POST")?.body).toEqual({ action: "close", note: "You must be 16 or older." });
});

function makeAppeal(id: string, over: Partial<AppealQueueItem> = {}): AppealQueueItem {
  return {
    id,
    reason: "My post was about thermodynamics.",
    created_at: now,
    appellant: "ada",
    decision: makeDecision({ can_appeal: false }),
    decided_by: "other_mod",
    own_decision: false,
    ...over,
  };
}

test("moderators review appeals, except against their own decisions", async () => {
  let appeals = [makeAppeal("a1"), makeAppeal("a2", { appellant: "bea", decided_by: "mod", own_decision: true })];
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("mod", "moderator") };
    if (method === "GET" && path === "/moderation/appeals") return { body: appeals };
    if (method === "POST" && path === "/moderation/appeals/a1/decide") {
      appeals = appeals.filter((a) => a.id !== "a1");
      return { status: 204 };
    }
  });
  openAt("/moderation?tab=appeals");
  const [first, own] = await screen.findAllByRole("listitem");
  expect(first).toHaveTextContent("@ada appeals:");
  expect(first).toHaveTextContent("My post was about thermodynamics.");
  expect(own).toHaveTextContent("You made this decision");
  expect(within(own!).getByRole("button", { name: "Overturn" })).toBeDisabled();

  fireEvent.click(within(first!).getByRole("button", { name: "Overturn" }));
  const dialog = await screen.findByRole("dialog", { name: "Overturn this decision?" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Overturn" }));
  await waitFor(() => expect(screen.getAllByRole("listitem")).toHaveLength(1));
  expect(calls.find((c) => c.method === "POST")?.body).toEqual({ outcome: "overturned", note: null });
});

function makeEntry(id: string, over: Partial<LogEntry> = {}): LogEntry {
  return {
    id,
    created_at: now,
    action: "remove",
    moderator: "mod",
    community: null,
    target_type: "post",
    target_id: "p1",
    target_summary: "Buy my essay service",
    note: null,
    report_reason: "spam",
    appeal: null,
    ...over,
  };
}

test("the log pages through every decision and filters by kind", async () => {
  const calls = mockApi((_, path) => {
    if (path === "/auth/session") return { body: sessionFor("mod", "admin") };
    if (path === "/moderation/log") {
      return {
        body: {
          items: [makeEntry("e1", { appeal: { status: "upheld", reason: "", created_at: now, decision_note: null, decided_at: now } })],
          next_cursor: "c2",
        },
      };
    }
    if (path === "/moderation/log?cursor=c2") return { body: { items: [makeEntry("e2", { action: "suspend", target_type: "user", moderator: null })], next_cursor: null } };
    if (path === "/moderation/log?action=add_moderator") {
      return { body: { items: [makeEntry("e3", { action: "add_moderator", target_type: "user", community: "physics", report_reason: null })], next_cursor: null } };
    }
  });
  openAt("/moderation?tab=log");
  const [first] = await screen.findAllByRole("listitem");
  expect(first).toHaveTextContent("Removed · Post");
  expect(first).toHaveTextContent("reported for Spam or advertising");
  expect(first).toHaveTextContent("Appealed: upheld");
  fireEvent.click(screen.getByRole("button", { name: "Show more" }));
  expect(await screen.findByText("Former moderator", { exact: false })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Show more" })).not.toBeInTheDocument();

  fireEvent.change(screen.getByRole("combobox", { name: "Show" }), { target: { value: "add_moderator" } });
  await waitFor(() => expect(screen.getAllByRole("listitem")[0]).toHaveTextContent("Made a moderator · Account · physics"));
  expect(calls.some((c) => c.path === "/moderation/log?action=add_moderator")).toBe(true);
});

test("a community's moderator removes a post from its menu", async () => {
  const post: Post = {
    id: "p1",
    author: { username: "bea", display_name: "Bea" },
    community: { slug: "physics", name: "Physics", symbol: "P" },
    status: "published",
    body: "Buy my course",
    body_html: "<p>Buy my course</p>",
    created_at: now,
    edited_at: null,
    comment_count: 0,
    insightful_count: 0,
    viewer: { insightful: false, bookmarked: false, own: false, moderate: true },
  };
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/feed?tab=for_you") return { body: { items: [post], next_cursor: null } };
    if (method === "POST" && path === "/communities/physics/removals") return { status: 204 };
  });
  openAt("/");
  const article = await screen.findByRole("article");
  fireEvent.click(within(article).getByRole("button", { name: "More options" }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Remove" }));
  const dialog = await screen.findByRole("dialog", { name: "Remove this post?" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Remove" }));
  expect(await within(article).findByText(/removed/i)).toBeInTheDocument();
  expect(calls.find((c) => c.method === "POST")?.body).toEqual({ target_type: "post", target_id: "p1", note: null });
});

test("an erased account's question shows Deleted account, with no profile link", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/questions/q1") {
      return {
        body: {
          id: "q1",
          title: "Why does entropy always increase?",
          author: { username: "deleted-account", display_name: null, deleted: true },
          community: null,
          status: "published",
          body: "In closed systems.",
          body_html: "<p>In closed systems.</p>",
          score: 0,
          answer_count: 0,
          accepted_answer_id: null,
          created_at: now,
          edited_at: null,
          viewer: { vote: 0, own: false, moderate: false },
          answers: [],
        },
      };
    }
  });
  openAt("/q/q1");
  expect(await screen.findByText("Deleted account")).toBeInTheDocument();
  expect(screen.getByText("Deleted account").closest("a")).toBeNull();
  expect(screen.queryByRole("link", { name: /deleted-account/ })).not.toBeInTheDocument();
});
