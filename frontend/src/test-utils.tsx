import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import { Providers } from "./app/providers";
import { routes } from "./app/router";

type Reply = { status?: number; body?: unknown };
/** Returns the reply, or a promise of it to hold the request until the test lets it go. */
export type Handler = (method: string, path: string, body: unknown) => Reply | undefined | Promise<Reply | undefined>;

/** Fake API: each call goes to the handler; unhandled calls fail the test. */
export function mockApi(handler: Handler) {
  const calls: { method: string; path: string; body: unknown; headers: Record<string, string> }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const method = init.method ?? "GET";
      const path = url.replace("/api/v1", "");
      const body = init.body ? JSON.parse(String(init.body)) : undefined;
      calls.push({ method, path, body, headers: (init.headers ?? {}) as Record<string, string> });
      const reply = await handler(method, path, body);
      if (!reply) throw new Error(`Unexpected request: ${method} ${path}`);
      const status = reply.status ?? 200;
      return new Response(status === 204 ? null : JSON.stringify(reply.body ?? {}), { status });
    }),
  );
  return calls;
}

export const signedOut = { status: 401, body: { error: { code: "not_signed_in", message: "Sign in", fields: {} } } };

export function openAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(
    <Providers>
      <RouterProvider router={router} />
    </Providers>,
  );
  return router;
}
