export type UnauthorizedActionResult =
  | "ignored_in_flight"
  | "refreshed"
  | "signed_out_refresh_failed"
  | "signed_out_loop_guard";

export interface RefreshSessionOutcome<TSession> {
  session: TSession | null;
  error: unknown;
}

export interface UnauthorizedHandlerDeps<TSession> {
  refreshSession: () => Promise<RefreshSessionOutcome<TSession>>;
  onRefreshed: (session: TSession) => void;
  onSignOut: () => Promise<void> | void;
}

export function createUnauthorizedRefreshGuard<TSession>() {
  let refreshInFlight = false;
  let refreshAttemptedSinceSuccess = false;

  return {
    markAuthenticatedSuccess() {
      refreshAttemptedSinceSuccess = false;
    },
    reset() {
      refreshInFlight = false;
      refreshAttemptedSinceSuccess = false;
    },
    async handleUnauthorized(
      deps: UnauthorizedHandlerDeps<TSession>
    ): Promise<UnauthorizedActionResult> {
      if (refreshInFlight) {
        return "ignored_in_flight";
      }

      if (refreshAttemptedSinceSuccess) {
        refreshAttemptedSinceSuccess = false;
        await deps.onSignOut();
        return "signed_out_loop_guard";
      }

      refreshInFlight = true;
      refreshAttemptedSinceSuccess = true;
      try {
        const { session, error } = await deps.refreshSession();
        if (error || !session) {
          refreshAttemptedSinceSuccess = false;
          await deps.onSignOut();
          return "signed_out_refresh_failed";
        }
        deps.onRefreshed(session);
        return "refreshed";
      } finally {
        refreshInFlight = false;
      }
    },
  };
}
