import type { Role } from "@/types";

export interface SessionUser {
  id: string;
  role: Role;
  email: string;
  token: string;
}

/**
 * Resolves the current session user from the configured auth provider
 * (Clerk or Auth0 per project-plan.md section 1/5). Server components/
 * routes should call this rather than reading cookies directly so the
 * provider can be swapped without touching call sites.
 *
 * Returns null until the provider SDK is wired up — callers should treat
 * that the same as "not logged in" (the backend will reject the request
 * with 401) rather than as an error.
 */
export async function getSessionUser(): Promise<SessionUser | null> {
  return null;
}
