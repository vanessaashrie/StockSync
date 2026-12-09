-- Enable Row Level Security on order_approvals (Milestone 3)
-- Run in Supabase SQL Editor AFTER Alembic migration 0005_order_approvals.

ALTER TABLE order_approvals ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Business members manage order approvals"
  ON order_approvals FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));
