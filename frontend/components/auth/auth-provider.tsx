"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { usePathname, useRouter } from "next/navigation";
import type { Session, User } from "@supabase/supabase-js";
import {
  AUTH_UNAUTHORIZED_EVENT,
  completeBusinessOnboarding,
  fetchAuthMe,
  setStoredAccessToken,
} from "@/lib/auth-api";
import { createUnauthorizedRefreshGuard } from "@/lib/auth-refresh-guard";
import { getSupabaseBrowserClient, isSupabaseConfigured } from "@/lib/supabase";
import type { BusinessUserProfile, OnboardingPayload } from "@/types/auth";

const PUBLIC_AUTH_ROUTES = ["/login", "/signup"];

interface AuthContextValue {
  user: User | null;
  session: Session | null;
  profile: BusinessUserProfile | null;
  hasMembership: boolean;
  loading: boolean;
  authConfigured: boolean;
  profileError: string | null;
  refreshProfile: () => Promise<void>;
  completeOnboarding: (payload: OnboardingPayload) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const authConfigured = isSupabaseConfigured();

  const [session, setSession] = useState<Session | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<BusinessUserProfile | null>(null);
  const [hasMembership, setHasMembership] = useState(false);
  const [loading, setLoading] = useState(authConfigured);
  const [profileError, setProfileError] = useState<string | null>(null);
  const refreshGuardRef = useRef(createUnauthorizedRefreshGuard<Session>());

  const syncMembership = useCallback(async (activeSession: Session | null) => {
    if (!activeSession?.access_token) {
      setStoredAccessToken(null);
      setProfile(null);
      setHasMembership(false);
      setProfileError(null);
      return;
    }

    setStoredAccessToken(activeSession.access_token);
    try {
      const me = await fetchAuthMe(activeSession.access_token);
      refreshGuardRef.current.markAuthenticatedSuccess();
      setProfile(me.business_user);
      setHasMembership(me.has_membership);
      setProfileError(null);

      // Auto-complete onboarding if user signed up with business_name metadata
      if (!me.has_membership) {
        const metaBusinessName =
          typeof activeSession.user.user_metadata?.business_name === "string"
            ? activeSession.user.user_metadata.business_name.trim()
            : "";
        if (metaBusinessName.length >= 2) {
          const metaFullName =
            typeof activeSession.user.user_metadata?.full_name === "string"
              ? activeSession.user.user_metadata.full_name.trim()
              : undefined;
          const onboarded = await completeBusinessOnboarding(
            activeSession.access_token,
            {
              business_name: metaBusinessName,
              full_name: metaFullName,
            }
          );
          setProfile(onboarded.business_user);
          setHasMembership(onboarded.has_membership);
        }
      }
    } catch (err) {
      setProfile(null);
      setHasMembership(false);
      setProfileError(
        err instanceof Error ? err.message : "Failed to load business membership."
      );
    }
  }, []);

  useEffect(() => {
    if (!authConfigured) {
      setStoredAccessToken(null);
      return;
    }

    const supabase = getSupabaseBrowserClient();
    let mounted = true;

    supabase.auth
      .getSession()
      .then(async ({ data }) => {
        if (!mounted) return;
        setSession(data.session);
        setUser(data.session?.user ?? null);
        await syncMembership(data.session);
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, nextSession) => {
      if (!mounted) return;
      if (event === "SIGNED_IN") {
        refreshGuardRef.current.markAuthenticatedSuccess();
      }
      setSession(nextSession);
      setUser(nextSession?.user ?? null);
      void syncMembership(nextSession).finally(() => {
        if (mounted) setLoading(false);
      });
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [authConfigured, syncMembership]);

  const signOut = useCallback(async () => {
    refreshGuardRef.current.reset();
    setStoredAccessToken(null);
    setSession(null);
    setUser(null);
    setProfile(null);
    setHasMembership(false);
    setProfileError(null);
    if (authConfigured) {
      await getSupabaseBrowserClient().auth.signOut();
    }
    router.replace("/login");
  }, [authConfigured, router]);

  useEffect(() => {
    const handleUnauthorized = () => {
      if (!authConfigured) return;
      void refreshGuardRef.current.handleUnauthorized({
        refreshSession: async () => {
          const { data, error } = await getSupabaseBrowserClient().auth.refreshSession();
          return { session: data.session, error };
        },
        onRefreshed: (nextSession) => {
          setSession(nextSession);
          setUser(nextSession.user);
          setStoredAccessToken(nextSession.access_token);
        },
        onSignOut: signOut,
      });
    };

    window.addEventListener(AUTH_UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => {
      window.removeEventListener(AUTH_UNAUTHORIZED_EVENT, handleUnauthorized);
    };
  }, [authConfigured, signOut]);

  useEffect(() => {
    if (loading) return;
    const isPublicAuth = PUBLIC_AUTH_ROUTES.some((route) =>
      pathname.startsWith(route)
    );
    if (!session && !isPublicAuth) {
      router.replace("/login");
    } else if (session && hasMembership && isPublicAuth) {
      router.replace("/");
    }
  }, [hasMembership, loading, pathname, router, session]);

  const refreshProfile = useCallback(async () => {
    if (!session) return;
    await syncMembership(session);
  }, [session, syncMembership]);

  const completeOnboarding = useCallback(
    async (payload: OnboardingPayload) => {
      if (!session?.access_token) {
        throw new Error("You must be signed in to complete business onboarding.");
      }
      const onboarded = await completeBusinessOnboarding(
        session.access_token,
        payload
      );
      setProfile(onboarded.business_user);
      setHasMembership(onboarded.has_membership);
      setProfileError(null);
      router.replace("/");
    },
    [router, session]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        session,
        profile,
        hasMembership,
        loading,
        authConfigured,
        profileError,
        refreshProfile,
        completeOnboarding,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return ctx;
}
