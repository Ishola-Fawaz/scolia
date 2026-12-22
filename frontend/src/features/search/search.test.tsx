import { fireEvent, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";
import type { SearchResults } from "./types";

const empty: SearchResults = { posts: [], questions: [], people: [], communities: [], next_cursor: null };
const question = {
  id: "q1",
  title: "Why does entropy always increase?",
  author: { username: "ada", display_name: "Ada" },
  community: null,
  status: "published" as const,
  body: "",
  body_html: "",
  score: 2,
  answer_count: 0,
  accepted_answer_id: null,
  created_at: new Date().toISOString(),
  edited_at: null,
  viewer: { vote: 0 as const, own: false },
};
const person = (n: number) => ({ username: `ada${n}`, display_name: null, institution: "University of Lagos", bio: null });

test("typing searches after a pause and groups results by type", async () => {
  const calls = mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/search?q=entro&type=all") {
      return { body: { ...empty, questions: [question], people: [1, 2, 3, 4, 5].map(person) } };
    }
    if (path === "/search?q=entro&type=people") return { body: { ...empty, people: [1, 2, 3, 4, 5, 6].map(person) } };
  });
  const router = openAt("/search");
  expect(screen.getByText(/Partial words work/)).toBeInTheDocument();
  fireEvent.change(screen.getByRole("searchbox", { name: "Search Scolia" }), { target: { value: "entro" } });

  // The search waits 300 ms after typing stops; on a busy machine that, plus rendering, can
  // pass the default one-second wait.
  const questions = await screen.findByRole("region", { name: "Questions" }, { timeout: 3000 });
  expect(within(questions).getByRole("link", { name: "Why does entropy always increase?" })).toHaveAttribute("href", "/q/q1");
  expect(router.state.location.search).toBe("?q=entro");
  expect(calls.filter((c) => c.path.startsWith("/search"))).toHaveLength(1);

  fireEvent.click(screen.getByRole("button", { name: "See all People" }));
  expect(await screen.findByRole("link", { name: "ada6" })).toHaveAttribute("href", "/u/ada6");
  expect(screen.getByRole("tab", { name: "People" })).toHaveAttribute("aria-selected", "true");
  expect(router.state.location.search).toBe("?q=entro&type=people");
});

test("an empty result says so", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/search?q=zzz&type=all") return { body: empty };
  });
  openAt("/search?q=zzz");
  expect(await screen.findByText("Nothing matches “zzz”. Try fewer or different words.")).toBeInTheDocument();
});
