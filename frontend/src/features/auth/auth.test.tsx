import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";

const profile = { username: "ada", display_name: "Ada Obi", bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" };
const detail = { ...profile, follower_count: 0, following_count: 0, viewer: null };
const noPosts = { items: [], next_cursor: null };
const session = (withProfile: boolean) => ({
  user: { id: "1", email: "ada@example.com", email_verified: true, role: "member" },
  profile: withProfile ? profile : null,
  csrf_token: "csrf-123",
});

function fill(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

test("signing in stores the session and shows the avatar", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return signedOut;
    if (method === "POST" && path === "/auth/login") return { body: session(true) };
  });
  const router = openAt("/sign-in");
  fill("Email", "ada@example.com");
  fill("Password", "correct horse battery");
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

  await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  expect(await screen.findByRole("link", { name: "Your profile" })).toBeInTheDocument();
  expect(calls.find((c) => c.path === "/auth/login")?.body).toEqual({
    email: "ada@example.com",
    password: "correct horse battery",
  });
});

test("a wrong password shows the API's message", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/auth/login")
      return { status: 401, body: { error: { code: "invalid_credentials", message: "That email and password don't match.", fields: {} } } };
  });
  openAt("/sign-in");
  fill("Email", "ada@example.com");
  fill("Password", "nope");
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("That email and password don't match.");
});

test("joining sends the checkboxes and then asks to check email", async () => {
  const calls = mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/auth/register") return { status: 202, body: { message: "ok" } };
  });
  openAt("/join");
  fill("Email", "ada@example.com");
  fill("Password", "correct horse battery");
  fireEvent.click(screen.getByLabelText("I'm 16 or older"));
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));

  expect(await screen.findByRole("heading", { name: "Check your email" })).toBeInTheDocument();
  expect(calls.find((c) => c.path === "/auth/register")?.body).toMatchObject({
    age_confirmed: true,
    policies_accepted: false,
  });
});

test("field errors from the API appear beside their fields", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/auth/register")
      return {
        status: 422,
        body: { error: { code: "validation_error", message: "Check", fields: { policies_accepted: "This is required to create an account." } } },
      };
  });
  openAt("/join");
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  const box = await screen.findByLabelText("I agree to the Terms of Service and Privacy Policy");
  expect(box).toHaveAccessibleDescription("This is required to create an account.");
});

test("a verification link is sent once, then onboarding starts", async () => {
  const calls = mockApi((_, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/auth/verify-email") return { body: session(false) };
    if (path === "/interests") return { body: [{ slug: "physics", name: "Physics" }] };
  });
  const router = openAt("/verify-email?token=abc");
  await waitFor(() => expect(router.state.location.pathname).toBe("/welcome"));
  expect(await screen.findByRole("heading", { name: "Set up your profile" })).toBeInTheDocument();
  expect(calls.filter((c) => c.path === "/auth/verify-email")).toHaveLength(1);
});

test("a session check that answers after the link is confirmed doesn't sign you out", async () => {
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  let checks = 0;
  let verified = 0;
  const calls = mockApi(async (method, path) => {
    if (path === "/auth/session") {
      checks += 1;
      if (checks > 1) return { body: session(false) };
      await held; // Sent as the page loaded, before the link was confirmed.
      return signedOut;
    }
    if (path === "/auth/verify-email") {
      verified += 1; // Links work once.
      if (verified > 1) return { status: 400, body: { error: { code: "invalid_token", message: "Used", fields: {} } } };
      return { body: session(false) };
    }
    if (path === "/interests") return { body: [{ slug: "physics", name: "Physics" }] };
    if (method === "PUT" && path === "/profiles/me") return { body: profile };
    if (path === "/profiles/ada") return { body: detail };
    if (path.startsWith("/feed")) return { body: noPosts };
  });
  const router = openAt("/verify-email?token=abc");
  await waitFor(() => expect(router.state.location.pathname).toBe("/welcome"));
  release();
  await new Promise((resolve) => setTimeout(resolve, 20));
  await screen.findByLabelText("Username");
  expect(router.state.location.pathname).toBe("/welcome");
  expect(calls.filter((c) => c.path === "/auth/verify-email")).toHaveLength(1);
  fill("Username", "ada");
  fireEvent.click(await screen.findByRole("button", { name: "Physics" }));
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  expect(calls.find((c) => c.method === "PUT")!.headers["X-CSRF-Token"]).toBe("csrf-123");
});

test("people without a profile are sent to onboarding, and saving sends the CSRF token", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return { body: session(false) };
    if (path === "/interests") return { body: [{ slug: "physics", name: "Physics" }] };
    if (method === "PUT" && path === "/profiles/me") return { body: profile };
    if (path === "/profiles/ada") return { body: detail };
    if (path.startsWith("/feed")) return { body: noPosts };
  });
  const router = openAt("/questions");
  await waitFor(() => expect(router.state.location.pathname).toBe("/welcome"));
  await screen.findByLabelText("Username");
  fill("Username", "ada");
  fireEvent.click(await screen.findByRole("button", { name: "Physics" }));
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));

  await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  const save = calls.find((c) => c.method === "PUT")!;
  expect(save.headers["X-CSRF-Token"]).toBe("csrf-123");
  expect(save.body).toMatchObject({ username: "ada", interests: ["physics"] });
  expect(await screen.findByRole("heading", { name: "Home" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Your profile" })).toBeInTheDocument();
});

test("a profile page shows public details and offers editing only to its owner", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session(true) };
    if (path === "/profiles/ada") return { body: { ...detail, bio: "Physics student", institution: "University of Ibadan" } };
    if (path.startsWith("/profiles/ada/posts")) return { body: noPosts };
  });
  openAt("/u/ada");
  expect(await screen.findByRole("heading", { name: "Ada Obi" })).toBeInTheDocument();
  expect(screen.getByText("University of Ibadan")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Edit profile" })).toBeInTheDocument();
  expect(screen.queryByText(/example\.com/)).not.toBeInTheDocument();
});

test("someone else's profile has no edit button", async () => {
  mockApi((_, path) => {
    if (path === "/auth/session") return { body: session(true) };
    if (path === "/profiles/bea") return { body: { ...detail, username: "bea", display_name: null, viewer: { following: false, blocked: false } } };
    if (path.startsWith("/profiles/bea/posts")) return { body: noPosts };
  });
  openAt("/u/bea");
  expect(await screen.findByRole("heading", { name: "bea" })).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "Edit profile" })).not.toBeInTheDocument();
});
