import assert from "node:assert/strict";
import test from "node:test";
import { createUnauthorizedRefreshGuard } from "./auth-refresh-guard.ts";

test("refreshes once on 401, then signs out if refreshed token still gets 401", async () => {
  const guard = createUnauthorizedRefreshGuard<{ access_token: string }>();
  let refreshCalls = 0;
  let signOutCalls = 0;
  const refreshedTokens: string[] = [];

  // 1. First 401 triggers a single refresh
  const first = await guard.handleUnauthorized({
    refreshSession: async () => {
      refreshCalls += 1;
      return { session: { access_token: "fresh-token" }, error: null };
    },
    onRefreshed: (session) => refreshedTokens.push(session.access_token),
    onSignOut: () => {
      signOutCalls += 1;
    },
  });
  assert.equal(first, "refreshed");
  assert.equal(refreshCalls, 1);
  assert.equal(signOutCalls, 0);
  assert.deepEqual(refreshedTokens, ["fresh-token"]);

  // 2. Second 401 before any authenticated success breaks the loop by signing out
  const second = await guard.handleUnauthorized({
    refreshSession: async () => {
      refreshCalls += 1;
      return { session: { access_token: "loop-token" }, error: null };
    },
    onRefreshed: (session) => refreshedTokens.push(session.access_token),
    onSignOut: () => {
      signOutCalls += 1;
    },
  });
  assert.equal(second, "signed_out_loop_guard");
  assert.equal(refreshCalls, 1);
  assert.equal(signOutCalls, 1);

  // 3. After an authenticated success, a future expired token can refresh normally again
  guard.markAuthenticatedSuccess();
  const third = await guard.handleUnauthorized({
    refreshSession: async () => {
      refreshCalls += 1;
      return { session: { access_token: "later-fresh-token" }, error: null };
    },
    onRefreshed: (session) => refreshedTokens.push(session.access_token),
    onSignOut: () => {
      signOutCalls += 1;
    },
  });
  assert.equal(third, "refreshed");
  assert.equal(refreshCalls, 2);
});
