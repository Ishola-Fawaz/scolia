/** The only place that calls the API. Paths are relative to /api/v1. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

let csrfToken: string | null = null;

/** Called whenever the session is loaded, so state-changing requests can prove they're from us. */
export function setCsrfToken(token: string | null): void {
  csrfToken = token;
}

export async function api<T>(path: string, init: { method?: string; body?: unknown } = {}): Promise<T> {
  const method = init.method ?? "GET";
  const headers: Record<string, string> = {};
  if (init.body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET" && csrfToken) headers["X-CSRF-Token"] = csrfToken;

  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      credentials: "same-origin",
      headers,
      body: init.body === undefined ? undefined : JSON.stringify(init.body),
    });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach Scolia. Check your internet connection and try again.");
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = data?.error;
    throw new ApiError(
      response.status,
      error?.code ?? "unknown_error",
      error?.message ?? "Scolia had a problem. Try again in a minute.",
      error?.fields,
    );
  }
  return data as T;
}

/**
 * Send a file as the request body, reporting progress (fetch can't report upload progress).
 * Its name travels in X-File-Name, URL-encoded.
 */
export function uploadFile<T>(path: string, file: File, onProgress: (fraction: number) => void): { done: Promise<T>; abort: () => void } {
  const request = new XMLHttpRequest();
  const done = new Promise<T>((resolve, reject) => {
    request.open("POST", `/api/v1${path}`);
    request.withCredentials = true;
    request.setRequestHeader("X-File-Name", encodeURIComponent(file.name));
    if (csrfToken) request.setRequestHeader("X-CSRF-Token", csrfToken);
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    };
    request.onload = () => {
      let data: { error?: { code?: string; message?: string; fields?: Record<string, string> } } | null;
      try {
        data = JSON.parse(request.responseText);
      } catch {
        data = null;
      }
      if (request.status >= 200 && request.status < 300) {
        resolve(data as T);
        return;
      }
      const error = data?.error;
      reject(
        new ApiError(
          request.status,
          error?.code ?? "unknown_error",
          error?.message ?? "Scolia had a problem. Try again in a minute.",
          error?.fields,
        ),
      );
    };
    request.onerror = () => reject(new ApiError(0, "network_error", "Can't reach Scolia. Check your internet connection and try again."));
    request.onabort = () => reject(new ApiError(0, "aborted", "Upload cancelled."));
    request.send(file);
  });
  return { done, abort: () => request.abort() };
}
