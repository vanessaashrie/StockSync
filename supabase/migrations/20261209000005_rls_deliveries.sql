-- Enable Row Level Security on deliveries (Milestone 5)
-- Run in Supabase SQL Editor AFTER Alembic migration 0007_deliveries_module.

ALTER TABLE deliveries ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Business members manage deliveries"
  ON deliveries FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));
