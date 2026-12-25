import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { mockApi, openAt, signedOut } from "../../test-utils";
import type { Decision } from "../moderation/types";
import type { Resource, StorageInfo } from "./types";

/** Uploads go through XMLHttpRequest, for their progress: this one finishes at once. */
class FakeUpload {
  static sent: { headers: Record<string, string>; body: File }[] = [];
  upload: { onprogress: ((event: ProgressEvent) => void) | null } = { onprogress: null };
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  onabort: (() => void) | null = null;
  status = 0;
  responseText = "";
  withCredentials = false;
  private headers: Record<string, string> = {};
  open() {}
  setRequestHeader(name: string, value: string) {
    this.headers[name] = value;
  }
  send(body: File) {
    FakeUpload.sent.push({ headers: this.headers, body });
    setTimeout(() => {
      this.upload.onprogress?.({ lengthComputable: true, loaded: 1, total: 2 } as ProgressEvent);
      this.status = 201;
      this.responseText = JSON.stringify({ id: "u1", name: body.name, size: body.size });
      this.onload?.();
    }, 0);
  }
  abort() {}
}

const profile = (username: string) => ({ username, display_name: null, bio: null, institution: null, interests: [], joined_at: "2026-12-01T00:00:00Z" });
const sessionFor = (username: string, role = "member") => ({
  user: { id: username, email: `${username}@example.com`, email_verified: true, role },
  profile: profile(username),
  csrf_token: "csrf",
});
const now = new Date().toISOString();
const storage: StorageInfo = { used: 1024 * 1024, quota: 500 * 1024 * 1024, max_file: 25 * 1024 * 1024, enabled: true, virus_scanning: false };

function makeResource(over: Partial<Resource> = {}, file: Partial<Resource["file"]> = {}): Resource {
  return {
    id: "r1",
    title: "Thermodynamics, week 6",
    body: "Notes",
    body_html: "<p>Notes on entropy.</p>",
    category: "notes",
    community: { slug: "physics", name: "Physics", symbol: "P" },
    author: { username: "ada", display_name: null },
    status: "published",
    created_at: now,
    edited_at: null,
    download_count: 3,
    file: {
      name: "week6.pdf",
      kind: "pdf",
      size: 2_516_582,
      pages: 18,
      width: null,
      height: null,
      status: "available",
      virus_scanned: false,
      excerpt: "Entropy always increases",
      problem: null,
      ...file,
    },
    viewer: { own: false, moderate: false, can_download: true },
    ...over,
  };
}

test("the library lists resources and filters them by kind", async () => {
  const calls = mockApi((_method, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/resources") return { body: { items: [makeResource()], next_cursor: null } };
    if (path === "/resources?category=slides") return { body: { items: [], next_cursor: null } };
  });
  openAt("/library");
  const link = await screen.findByRole("link", { name: /Thermodynamics, week 6/ });
  expect(link).toHaveAttribute("href", "/r/r1");
  expect(within(link).getByText("2.4 MB")).toBeInTheDocument();
  expect(within(link).getByText("18 pages")).toBeInTheDocument();
  expect(within(link).getByText("Not virus-scanned")).toBeInTheDocument();
  expect(screen.queryByRole("tab", { name: "Your uploads" })).not.toBeInTheDocument(); // signed out

  fireEvent.click(screen.getByRole("button", { name: "Slides" }));
  expect(await screen.findByText(/Nothing here yet/)).toBeInTheDocument();
  expect(calls.some((c) => c.path === "/resources?category=slides")).toBe(true);
});

test("a member downloads; a visitor is asked to sign in", async () => {
  mockApi((_method, path) => {
    if (path === "/auth/session") return { body: sessionFor("bea") };
    if (path === "/resources/r1") return { body: makeResource() };
  });
  openAt("/r/r1");
  expect(await screen.findByRole("heading", { name: "Thermodynamics, week 6" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Download" })).toHaveAttribute("href", "/api/v1/resources/r1/download");
  expect(screen.getByText("Entropy always increases")).toBeInTheDocument();
  expect(screen.getByText(/no virus scanner runs here yet/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Send a copyright notice" })).toHaveAttribute("href", "/copyright?resource=r1");
  fireEvent.click(screen.getByRole("button", { name: "More options for this resource" }));
  expect(screen.getByRole("menuitem", { name: "Report resource" })).toBeInTheDocument();
});

test("visitors see a sign-in link instead of the download", async () => {
  mockApi((_method, path) => {
    if (path === "/auth/session") return signedOut;
    if (path === "/resources/r1") return { body: makeResource({ viewer: { own: false, moderate: false, can_download: false } }, { virus_scanned: true }) };
  });
  openAt("/r/r1");
  expect(await screen.findByRole("link", { name: "Sign in to download" })).toHaveAttribute("href", "/sign-in");
  expect(screen.queryByRole("link", { name: "Download" })).not.toBeInTheDocument();
  expect(screen.getByText("Scanned")).toBeInTheDocument();
});

test("the uploader sees a file being checked, then why it was refused", async () => {
  let checks = 0;
  mockApi((_method, path) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/resources/r1") {
      checks += 1;
      const own = { own: true, moderate: false, can_download: false };
      return checks === 1
        ? { body: makeResource({ viewer: own }, { status: "checking", excerpt: null }) }
        : { body: makeResource({ viewer: own }, { status: "rejected", excerpt: null, problem: "This file contains macros." }) };
    }
  });
  openAt("/r/r1");
  expect(await screen.findByText(/Your file is being checked/)).toBeInTheDocument();
  expect(await screen.findByText("This file contains macros.", {}, { timeout: 6000 })).toBeInTheDocument();
  expect(screen.getByText("Not available")).toBeInTheDocument();
});

test("a file uploads as soon as it's chosen, and is shared with a confirmation", async () => {
  vi.stubGlobal("XMLHttpRequest", FakeUpload);
  FakeUpload.sent.length = 0;
  const calls = mockApi((method, path, body) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/library/storage") return { body: storage };
    if (path === "/communities?mine=true") return { body: [] };
    if (method === "POST" && path === "/resources") return { status: 201, body: makeResource({ id: "r9", ...(body as object) }) };
    if (path === "/resources/r9") return { body: makeResource({ id: "r9" }) };
  });
  openAt("/library/upload");
  expect(await screen.findByText(/Copyrighted textbooks and paid materials aren't allowed/)).toBeInTheDocument();
  expect(screen.getByText(/You've used 1 MB of 500 MB/)).toBeInTheDocument();

  const chosen = new File(["%PDF-1.4"], "week_6-notes.pdf", { type: "application/pdf" });
  fireEvent.change(screen.getByLabelText("File"), { target: { files: [chosen] } });
  expect(await screen.findByText(/Uploaded\. Scolia checks it/)).toBeInTheDocument();
  expect(FakeUpload.sent).toHaveLength(1);
  expect(FakeUpload.sent[0]?.body).toBe(chosen);
  expect(FakeUpload.sent[0]?.headers).toEqual({ "X-File-Name": "week_6-notes.pdf", "X-CSRF-Token": "csrf" });
  expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("week 6 notes");

  const share = screen.getByRole("button", { name: "Share resource" });
  fireEvent.change(screen.getByRole("combobox", { name: "Kind of resource" }), { target: { value: "notes" } });
  expect(share).toBeDisabled(); // the rights confirmation is still missing
  fireEvent.click(screen.getByRole("checkbox", { name: /I have the right to share this file/ }));
  fireEvent.click(share);
  expect(await screen.findByRole("heading", { name: "Thermodynamics, week 6" })).toBeInTheDocument();
  const sent = calls.find((c) => c.method === "POST" && c.path === "/resources");
  expect(sent?.body).toEqual({ file_id: "u1", title: "week 6 notes", body: "", category: "notes", community: null, rights_confirmed: true });
});

test("anyone can send a copyright notice and gets a reference", async () => {
  const calls = mockApi((method, path) => {
    if (path === "/auth/session") return signedOut;
    if (method === "POST" && path === "/copyright-notices") return { status: 201, body: { reference: "1A2B3C4D" } };
  });
  openAt("/copyright?resource=r1");
  const link = await screen.findByRole("textbox", { name: "Link to the resource" });
  expect(link).toHaveValue(`${window.location.origin}/r/r1`);
  fireEvent.change(screen.getByRole("textbox", { name: "Your copyrighted work" }), { target: { value: "Engineering Thermodynamics, chapter 4" } });
  fireEvent.change(screen.getByRole("textbox", { name: "Your full name" }), { target: { value: "Rae Holder" } });
  fireEvent.change(screen.getByRole("textbox", { name: "Your email address" }), { target: { value: "rae@publisher.example" } });
  fireEvent.click(screen.getByRole("radio", { name: "Authorised to act for the owner" }));
  const send = screen.getByRole("button", { name: "Send notice" });
  fireEvent.click(screen.getByRole("checkbox", { name: /good faith/ }));
  fireEvent.click(screen.getByRole("checkbox", { name: /information in this notice is accurate/ }));
  expect(send).toBeDisabled(); // no signature yet
  fireEvent.change(screen.getByRole("textbox", { name: "Signature" }), { target: { value: "Rae Holder" } });
  fireEvent.click(send);
  expect(await screen.findByText(/Your reference is 1A2B3C4D/)).toBeInTheDocument();
  expect(calls.find((c) => c.path === "/copyright-notices")?.body).toMatchObject({ relationship: "agent", good_faith: true, accurate: true });
});

test("a takedown shows the notice and takes a counter-notice", async () => {
  const takedown: Decision = {
    id: "d7",
    action: "takedown",
    target_type: "resource",
    excerpt: "Thermodynamics, week 6",
    note: null,
    community: null,
    created_at: now,
    can_appeal: false,
    appeal: null,
    copyright: { claimant: "Rae Holder", work: "Engineering Thermodynamics, chapter 4", counter_notice: null, restored: false, can_counter: true },
  };
  mockApi((method, path) => {
    if (path === "/auth/session") return { body: sessionFor("ada") };
    if (path === "/decisions/d7") return { body: takedown };
    if (method === "POST" && path === "/decisions/d7/counter-notice") {
      return { status: 201, body: { ...takedown, copyright: { ...takedown.copyright!, counter_notice: { created_at: now }, can_counter: false } } };
    }
  });
  openAt("/decisions/d7");
  expect(await screen.findByRole("heading", { name: "Your resource was taken down" })).toBeInTheDocument();
  expect(screen.getByText("Rae Holder says this resource copies their work:")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Send appeal" })).not.toBeInTheDocument();
  fireEvent.change(screen.getByRole("textbox", { name: "Your full name" }), { target: { value: "Ada Okafor" } });
  fireEvent.change(screen.getByRole("textbox", { name: "Your postal address or phone number" }), { target: { value: "12 Campus Road" } });
  fireEvent.change(screen.getByRole("textbox", { name: "Why the takedown was a mistake" }), { target: { value: "These are my own notes." } });
  fireEvent.click(screen.getByRole("checkbox", { name: /good faith/ }));
  fireEvent.click(screen.getByRole("checkbox", { name: /I agree to my name and contact details/ }));
  fireEvent.click(screen.getByRole("button", { name: "Send counter-notice" }));
  expect(await screen.findByText(/You sent a counter-notice on/)).toBeInTheDocument();
});

test("only admins see copyright notices", async () => {
  mockApi((_method, path) => {
    if (path === "/auth/session") return { body: sessionFor("boss", "admin") };
    if (path === "/moderation/reports") return { body: [] };
    if (path === "/copyright/notices") {
      return {
        body: [
          {
            id: "n1",
            reference: "1A2B3C4D",
            status: "open",
            created_at: now,
            claimant_name: "Rae Holder",
            claimant_email: "rae@publisher.example",
            relationship: "agent",
            work: "Engineering Thermodynamics, chapter 4",
            signature: "Rae Holder",
            resource_title: "Thermodynamics, week 6",
            resource: { id: "r1", title: "Thermodynamics, week 6", status: "published", uploader: "ada", uploader_strikes: 1 },
            note: null,
            handled_by: null,
            handled_at: null,
            counter_notice: null,
          },
        ],
      };
    }
  });
  openAt("/moderation");
  fireEvent.click(await screen.findByRole("tab", { name: "Copyright" }));
  expect(await screen.findByText(/Shared by @ada, who has 1 copyright strike$/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Take down" })).toBeInTheDocument();
  await waitFor(() => expect(screen.getByText(/1A2B3C4D/)).toBeInTheDocument());
});

test("moderators who aren't admins have no copyright tab", async () => {
  mockApi((_method, path) => {
    if (path === "/auth/session") return { body: sessionFor("mod", "moderator") };
    if (path === "/moderation/reports") return { body: [] };
  });
  openAt("/moderation");
  expect(await screen.findByRole("tab", { name: "Reports" })).toBeInTheDocument();
  expect(screen.queryByRole("tab", { name: "Copyright" })).not.toBeInTheDocument();
});
