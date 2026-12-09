import {
  BarChart3,
  Bot,
  Boxes,
  ClipboardList,
  IndianRupee,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  Store,
  Truck,
  type LucideIcon,
} from "lucide-react";
import type { NavItemConfig } from "@/types/navigation";

export interface NavItem extends NavItemConfig {
  icon: LucideIcon;
}

export const NAV_ITEMS: NavItem[] = [
  {
    key: "overview",
    label: "Overview",
    href: "/",
    icon: LayoutDashboard,
    description: "Wholesale operations snapshot, system readiness, and approval queue.",
  },
  {
    key: "inventory",
    label: "Inventory",
    href: "/inventory",
    icon: Boxes,
    description: "SKU catalog, stock levels, reorder thresholds, and CSV/Excel import.",
  },
  {
    key: "orders",
    label: "Orders",
    href: "/orders",
    icon: ClipboardList,
    description: "All WhatsApp and dashboard wholesale orders across fulfillment stages.",
  },
  {
    key: "approvals",
    label: "Approvals",
    href: "/approvals",
    icon: ShieldCheck,
    description: "Human-in-the-loop review before stock deduction and dispatch scheduling.",
  },
  {
    key: "deliveries",
    label: "Deliveries",
    href: "/deliveries",
    icon: Truck,
    description: "Track scheduled, dispatched, delivered, and failed order deliveries.",
  },
  {
    key: "retailers",
    label: "Retailers",
    href: "/retailers",
    icon: Store,
    description: "Kirana and retailer accounts, WhatsApp IDs, and credit limits.",
  },
  {
    key: "payments",
    label: "Payments",
    href: "/payments",
    icon: IndianRupee,
    description: "Receivables, partial settlements, and outstanding retailer balances.",
  },
  {
    key: "analytics",
    label: "Analytics",
    href: "/analytics",
    icon: BarChart3,
    description: "Revenue trends, fast-moving SKUs, and fulfillment velocity.",
  },
  {
    key: "ai-assistant",
    label: "AI Assistant",
    href: "/ai-assistant",
    icon: Bot,
    description: "Gemini-powered Hinglish and natural-language order & inventory copilot.",
  },
  {
    key: "settings",
    label: "Settings",
    href: "/settings",
    icon: Settings,
    description: "Business profile, WhatsApp Cloud API, delivery capacity, and team roles.",
  },
];
