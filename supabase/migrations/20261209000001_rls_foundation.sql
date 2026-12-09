-- StockSync Defense-in-Depth Row Level Security (RLS) Foundation
-- Run this in Supabase SQL Editor AFTER applying Alembic migration 0001_initial_foundation.
-- Primary tenant authorization is enforced in FastAPI services via verified business_users membership;
-- these RLS policies add a second database-level isolation boundary.

ALTER TABLE businesses ENABLE ROW LEVEL SECURITY;
ALTER TABLE business_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE retailers ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;

-- Helper function: checks whether the authenticated Supabase user belongs to a business
CREATE OR REPLACE FUNCTION public.is_business_member(target_business_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.business_users bu
    WHERE bu.business_id = target_business_id
      AND bu.auth_user_id = auth.uid()
      AND bu.is_active = true
  );
$$;

CREATE POLICY "Members can view their businesses"
  ON businesses FOR SELECT
  USING (public.is_business_member(id));

CREATE POLICY "Members can view own business memberships"
  ON business_users FOR SELECT
  USING (auth_user_id = auth.uid() OR public.is_business_member(business_id));

CREATE POLICY "Business members manage products"
  ON products FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));

CREATE POLICY "Business members manage retailers"
  ON retailers FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));

CREATE POLICY "Business members manage orders"
  ON orders FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));

CREATE POLICY "Business members manage order items"
  ON order_items FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));
