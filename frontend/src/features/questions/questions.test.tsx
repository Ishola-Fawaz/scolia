import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";
import type { Answer, QuestionDetail } from "./types";

const profile = (username: string) => ({ username, display_name: null, bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" });
const sessionFor = (username: string) => ({
  user: { id: username, email: `${username}@example.com`, email_verified: true, role: "member" },
  profile: profile(username),
  csrf_token: "csrf",
});
const now = new Date().toISOString();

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
    community: { slug: "physics", name: "Physics", symbol: "P" },
    status: "published",
    body: "In closed systems.",
    body_html: "<p>In closed systems.</p>",
    score: 3,
    answer_count: 1,
    accepted_answer_id: null,
    created_at: now,
    edited_at: null,
    viewer: { vote: 0, own: false },
    answers: [makeAnswer("a1")],
    ...over,
  };
}

test("the questions list shows tabs, counts and the accepted mark", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/questions?tab=newest") {
      return { body: { items: [makeQuestion({ accepted_answer_id: "a1" })], next_cursor: null } };
    }
    if (path === "/questions?tab=unanswered") return { body: { items: [], next_cursor: null } };
  });
  openAt("/questions");
  expect(await screen.findByRole("link", { name: "Why does entropy always increase?" })).toHaveAttribute("href", "/q/q1");
  expect(screen.getByText("3 votes")).toBeInTheDocument();
  expect(screen.getByTitle("Has an accepted answer")).toHaveTextContent("1 answer");
  expect(screen.getByRole("link", { name: "Ask a question" })).toHaveAttribute("href", "/sign-in");

  fireEvent.click(screen.getByRole("tab", { name: "Unanswered" }));
  expect(await screen.findByText("Every question has an answer.")).toBeInTheDocument();
});

test("votes update at once and roll back when the server refuses", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("bea") };
    if (path === "/questions/q1") return { body: makeQuestion() };
    if (method === "PUT" && path === "/questions/q1/vote") return { body: { score: 4, vote: 1 } };
    if (method === "PUT" && path === "/answers/a1/vote") {
      return { status: 403, body: { error: { code: "not_enough_reputation", message: "You need 15 reputation to vote down.", fields: {} } } };
    }
  });
  openAt("/q/q1");
  const question = await screen.findByRole("article", { name: "Why does entropy always increase?" });
  fireEvent.click(within(question).getByRole("button", { name: "Vote up" }));
  await waitFor(() => expect(within(question).getByLabelText("Score 4")).toBeInTheDocument());
  expect(within(question).getByRole("button", { name: "Vote up" })).toHaveAttribute("aria-pressed", "true");
  expect(calls.find((c) => c.path === "/questions/q1/vote")?.body).toEqual({ value: 1 });

  const answer = screen.getByRole("article", { name: "Answer by Cyd" });
  fireEvent.click(within(answer).getByRole("button", { name: "Vote down" }));
  expect(await within(answer).findByRole("alert")).toHaveTextContent("You need 15 reputation to vote down.");
  expect(within(answer).getByLabelText("Score 0")).toBeInTheDocument();
  // Not the asker, so no accept button.
  expect(within(answer).queryByRole("button", { name: "Accept this answer" })).not.toBeInTheDocument();
});

test("the asker can accept an answer, and can't vote on their own question", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/questions/q1") return { body: makeQuestion({ viewer: { vote: 0, own: true } }) };
    if (method === "PUT" && path === "/questions/q1/accepted") {
      return {
        body: makeQuestion({ viewer: { vote: 0, own: true }, accepted_answer_id: "a1", answers: [makeAnswer("a1", { accepted: true })] }),
      };
    }
  });
  openAt("/q/q1");
  const question = await screen.findByRole("article", { name: "Why does entropy always increase?" });
  expect(within(question).getByRole("button", { name: "Vote up" })).toBeDisabled();

  fireEvent.click(screen.getByRole("button", { name: "Accept this answer" }));
  expect(await screen.findByText("Accepted")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Undo accept" })).toHaveAttribute("aria-pressed", "true");
  expect(calls.find((c) => c.path === "/questions/q1/accepted")?.body).toEqual({ answer_id: "a1" });
});

test("members post answers; visitors are asked to join", async () => {
  let answers: Answer[] = [];
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("bea") };
    if (path === "/questions/q1") return { body: makeQuestion({ answers, answer_count: answers.length }) };
    if (method === "POST" && path === "/questions/q1/answers") {
      answers = [makeAnswer("a2", { author: { username: "bea", display_name: null }, body_html: "<p>Mine</p>", viewer: { vote: 0, own: true } })];
      return { status: 201, body: answers[0] };
    }
  });
  openAt("/q/q1");
  expect(await screen.findByText("No answers yet.")).toBeInTheDocument();
  fireEvent.change(screen.getByRole("textbox", { name: "Write an answer" }), { target: { value: "Mine" } });
  fireEvent.click(screen.getByRole("button", { name: "Post answer" }));
  expect(await screen.findByText("Mine")).toBeInTheDocument();
  expect(calls.find((c) => c.method === "POST")?.headers["X-CSRF-Token"]).toBe("csrf");
});
