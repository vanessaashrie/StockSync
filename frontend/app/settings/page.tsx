"use client";

import { useEffect, useState } from "react";
import { Settings } from "lucide-react";
import { useAuth } from "@/components/auth/auth-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  getAutoApprovalSettings,
  updateAutoApprovalSettings,
} from "@/lib/settings-api";
import { ApiError } from "@/lib/inventory-api";

export default function SettingsPage() {
  const { profile } = useAuth();
  const [enabled, setEnabled] = useState(false);
  const [limit, setLimit] = useState("10000.00");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAutoApprovalSettings()
      .then((settings) => {
        setEnabled(settings.auto_approval_enabled);
        setLimit(String(settings.auto_approval_limit));
      })
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Unable to load settings.");
      })
      .finally(() => setLoading(false));
  }, []);

  const canManage = profile?.role === "owner" || profile?.role === "manager";

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h2 className="text-lg font-semibold tracking-tight text-[#242424]">Business Settings</h2>
        <p className="text-xs text-[#737373]">Configure approval and operational business rules.</p>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
          <div className="flex items-center gap-2">
            <Settings className="h-4 w-4 text-[#AA0003]" />
            <CardTitle>Automatic Order Approval</CardTitle>
          </div>
          <Badge variant={enabled ? "success" : "neutral"}>
            {enabled ? "Enabled" : "Disabled"}
          </Badge>
        </CardHeader>
        <CardContent className="pt-4">
          <p className="text-xs leading-relaxed text-[#737373]">
            Orders up to your configured amount will be automatically approved. Orders above this amount will require manual approval.
          </p>

          {loading ? (
            <p className="mt-4 text-xs text-[#737373]">Loading configuration...</p>
          ) : (
            <form
              className="mt-4 space-y-4"
              onSubmit={(event) => {
                event.preventDefault();
                setSaving(true);
                setError(null);
                setMessage(null);
                updateAutoApprovalSettings({
                  auto_approval_enabled: enabled,
                  auto_approval_limit: limit,
                })
                  .then((settings) => {
                    setEnabled(settings.auto_approval_enabled);
                    setLimit(String(settings.auto_approval_limit));
                    setMessage("Automatic approval settings saved.");
                  })
                  .catch((err) => {
                    setError(err instanceof ApiError ? err.message : "Unable to save settings.");
                  })
                  .finally(() => setSaving(false));
              }}
            >
              <label className="flex items-center justify-between rounded-md border border-[#EAEAEA] px-3 py-3">
                <div>
                  <span className="block text-xs font-semibold text-[#242424]">Enable automatic approval</span>
                  <span className="mt-1 block text-[11px] text-[#737373]">Apply to eligible dashboard and WhatsApp orders.</span>
                </div>
                <input
                  type="checkbox"
                  checked={enabled}
                  disabled={!canManage || saving}
                  onChange={(event) => setEnabled(event.target.checked)}
                  className="h-4 w-4 accent-[#AA0003]"
                />
              </label>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-[#242424]">Maximum order amount (₹)</label>
                <Input
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={limit}
                  disabled={!canManage || saving}
                  onChange={(event) => setLimit(event.target.value)}
                />
              </div>

              {error ? <p className="text-xs font-medium text-[#AA0003]">{error}</p> : null}
              {message ? <p className="text-xs font-medium text-green-700">{message}</p> : null}

              <Button type="submit" disabled={!canManage || saving}>
                {saving ? "Saving..." : "Save Changes"}
              </Button>
              {!canManage ? (
                <p className="text-[11px] text-[#737373]">Only owners and managers can change this setting.</p>
              ) : null}
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}