export type NavKey =
  | "overview"
  | "inventory"
  | "orders"
  | "approvals"
  | "retailers"
  | "payments"
  | "analytics"
  | "ai-assistant"
  | "settings";

export interface NavItemConfig {
  key: NavKey;
  label: string;
  href: string;
  description: string;
}
