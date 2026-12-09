"use client";

import { Settings } from "lucide-react";
import { PagePlaceholder } from "@/components/layout/page-placeholder";

export default function SettingsPage() {
  return (
    <PagePlaceholder
      title="Business Settings"
      description="Configure business profile, delivery capacity, team access, and WhatsApp integration."
      milestoneNote="Planned: Milestone 2–3"
      icon={Settings}
      plannedCapabilities={[
        "Manage business GSTIN, currency (INR), and daily delivery capacity.",
        "Invite staff and assign owner, manager, or staff roles via Supabase Auth.",
        "Connect Meta WhatsApp Cloud API phone number ID and webhook verify token.",
      ]}
    />
  );
}
