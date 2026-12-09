-- Enable Row Level Security on inventory_movements (Milestone 2)
-- Run in Supabase SQL Editor AFTER Alembic migration 0002_inventory_module.

ALTER TABLE inventory_movements ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Business members manage inventory movements"
  ON inventory_movements FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));
