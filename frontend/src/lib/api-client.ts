import { getSessionUser } from "@/lib/auth";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface RequestOptions extends RequestInit {
  authToken?: string;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { authToken, headers, ...rest } = options;

  const response = await fetch(`${API_BASE_URL}/api/v1${path}`, {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

/** Like apiFetch, but for binary responses (e.g. a generated PDF) instead of JSON. */
export async function apiFetchBlob(path: string, options: RequestOptions = {}): Promise<Blob> {
  const { authToken, headers, ...rest } = options;

  const response = await fetch(`${API_BASE_URL}/api/v1${path}`, {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }

  return response.blob();
}

interface FetchResult<T> {
  data: T;
  /** Set when the request didn't succeed; the page should still render using `data` (the fallback). */
  error: string | null;
}

/**
 * Server-component helper that attaches the current session's token (if
 * any) and turns common failure modes — not logged in, or the backend
 * being unreachable — into a message instead of a thrown error, since
 * a Server Component throwing renders the whole route's error boundary.
 */
export async function fetchWithSession<T>(path: string, fallback: T): Promise<FetchResult<T>> {
  const session = await getSessionUser();
  try {
    const data = await apiFetch<T>(path, { authToken: session?.token });
    return { data, error: null };
  } catch (err) {
    if (err instanceof ApiError) {
      if (err.status === 401) return { data: fallback, error: "Sign in to view this data." };
      if (err.status === 404) return { data: fallback, error: "Not found." };
      if (err.status === 503) return { data: fallback, error: "This feature isn't fully configured yet." };
      return { data: fallback, error: `Request failed (${err.status}).` };
    }
    return { data: fallback, error: "Unable to reach the server right now." };
  }
}
