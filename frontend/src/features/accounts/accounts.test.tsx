import { fireEvent, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";
import type { Community, Moderator } from "../communities/types";

const profile = { username: "ada", display_name: "Ada Obi", bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" };
const session = { user: { id: "1", email: "ada@example.com", email_verified: true, role: "member" }, profile, csrf_token: "csrf" };

test("members download their data, and deleting needs their password", async () => {
  let signedIn = true;
  const calls = mockApi((method, path, body) => {
    if (path === "/auth/session") return signedIn ? { body: session } : signedOut;
    if (method === "POST" && path === "/account/deletion") {
      if ((body as { password: string }).password !== "correct horse battery") {
        return { status: 403, body: { error: { code: "wrong_password", message: "That password isn't right.", fields: {} } } };
      }
      signedIn = false;
      return { body: { erase_on: "2027-01-22T12:00:00Z" } };
    }
  });
  openAt("/account");
  expect(await screen.findByRole("heading", { name: "Account" })).toBeInTheDocument();
  const download = screen.getByRole("link", { name: "Download your data" });
  expect(download).toHaveAttribute("href", "/api/v1/account/export");
  expect(download).toHaveAttribute("download");

  fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
  const dialog = await screen.findByRole("dialog", { name: "Delete your account?" });
  const password = within(dialog).getByLabelText("Password");
  fireEvent.change(password, { target: { value: "wrong" } });
  fireEvent.click(within(dialog).getByRole("button", { name: "Delete account" }));
  expect(await within(dialog).findByText("That password isn't right.")).toBeInTheDocument();

  fireEvent.change(password, { target: { value: "correct horse battery" } });
  fireEvent.click(within(dialog).getByRole("button", { name: "Delete account" }));
  expect(await screen.findByText(/Your account is closed. It will be erased on (22 January 2027|January 22, 2027)/)).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Sign in to Scolia" })).toBeInTheDocument();
  const sent = calls.filter((c) => c.path === "/account/deletion");
  expect(sent.at(-1)?.body).toEqual({ password: "correct horse battery" });
  expect(sent.at(-1)?.headers["X-CSRF-Token"]).toBe("csrf");
});

test("signing in within 30 days keeps the account, and says so", async () => {
  mockApi((method, path) => {
    if (path === "/auth/session") return signedOut;
    if (method === "POST" && path === "/auth/login") return { body: { ...session, reopened: true } };
  });
  openAt("/sign-in");
  fireEvent.change(await screen.findByLabelText("Email"), { target: { value: "ada@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "correct horse battery" } });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByText("Welcome back. Your account won't be deleted.")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Account" })).toBeInTheDocument();
});

test("a suspended member is offered an appeal, which proves who they are", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return signedOut;
    if (method === "POST" && path === "/auth/login") {
      return {
        status: 403,
        body: { error: { code: "account_suspended", message: "This account is suspended. You can appeal if you think it's a mistake.", fields: {} } },
      };
    }
    if (method === "POST" && path === "/appeals/suspension") return { status: 202, body: { message: "ok" } };
  });
  openAt("/sign-in");
  fireEvent.change(await screen.findByLabelText("Email"), { target: { value: "ada@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "correct horse battery" } });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  fireEvent.click(await screen.findByRole("link", { name: "Appeal this suspension" }));

  expect(await screen.findByRole("heading", { name: "Appeal a suspension" })).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "correct horse battery" } });
  fireEvent.change(screen.getByLabelText("Why should this be looked at again?"), {
    target: { value: "I only posted my own lecture notes." },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send appeal" }));
  expect(await screen.findByText(/A moderator will review your appeal/)).toBeInTheDocument();
  expect(calls.find((c) => c.path === "/appeals/suspension")?.body).toEqual({
    email: "ada@example.com",
    password: "correct horse battery",
    reason: "I only posted my own lecture notes.",
  });
});

function makeCommunity(over: Partial<Community> = {}): Community {
  return {
    slug: "physics",
    name: "Physics",
    symbol: "P",
    description: "From classical mechanics to quantum fields.",
    rules: "",
    member_count: 3,
    created_at: "2026-12-01T00:00:00Z",
    viewer: { member: true, role: "moderator" },
    ...over,
  };
}

test("a community's moderators write its rules and choose other moderators", async () => {
  let community = makeCommunity();
  let moderators: Moderator[] = [{ username: "ada", display_name: "Ada Obi" }];
  const calls = mockApi((method, path, body) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/communities/physics") return { body: community };
    if (method === "GET" && path === "/communities/physics/moderators") return { body: moderators };
    if (method === "PUT" && path === "/communities/physics/rules") {
      community = { ...community, rules: (body as { rules: string }).rules };
      return { body: community };
    }
    if (method === "PUT" && path === "/communities/physics/moderators/bea") {
      moderators = [...moderators, { username: "bea", display_name: null }];
      return { body: moderators };
    }
  });
  openAt("/c/physics?tab=about");
  expect(await screen.findByText("No rules yet.")).toBeInTheDocument();
  const moderatorList = screen.getByRole("region", { name: "Moderators" });
  expect(await within(moderatorList).findByRole("link", { name: /Ada Obi/ })).toHaveAttribute("href", "/u/ada");

  fireEvent.click(screen.getByRole("button", { name: "Edit rules" }));
  const dialog = await screen.findByRole("dialog", { name: "Community rules" });
  fireEvent.change(within(dialog).getByRole("textbox", { name: "Rules" }), { target: { value: "1. Cite your sources." } });
  fireEvent.click(within(dialog).getByRole("button", { name: "Save rules" }));
  const rules = screen.getByRole("region", { name: "Rules" });
  expect(await within(rules).findByText("1. Cite your sources.")).toBeInTheDocument();

  fireEvent.change(screen.getByRole("textbox", { name: "Add a moderator" }), { target: { value: "@bea" } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  expect(await within(moderatorList).findByRole("link", { name: /bea/ })).toHaveAttribute("href", "/u/bea");
  expect(calls.some((c) => c.method === "PUT" && c.path === "/communities/physics/moderators/bea")).toBe(true);
});

test("members who don't moderate see the rules but can't change them", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session };
    if (path === "/communities/physics") return { body: makeCommunity({ rules: "Be kind.", viewer: { member: true, role: "member" } }) };
    if (path === "/communities/physics/moderators") return { body: [{ username: "bea", display_name: null }] };
  });
  openAt("/c/physics?tab=about");
  expect(await screen.findByText("Be kind.")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Edit rules" })).not.toBeInTheDocument();
  const moderatorList = screen.getByRole("region", { name: "Moderators" });
  expect(await within(moderatorList).findByRole("link", { name: /bea/ })).toBeInTheDocument();
  expect(within(moderatorList).queryByRole("button")).not.toBeInTheDocument();
  expect(screen.queryByRole("textbox", { name: "Add a moderator" })).not.toBeInTheDocument();
});
