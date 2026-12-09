-- Enable Row Level Security on payments (Milestone 4)
-- Run in Supabase SQL Editor AFTER Alembic migration 0006_payments_module.

ALTER TABLE payments ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Business members manage payments"
  ON payments FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));
