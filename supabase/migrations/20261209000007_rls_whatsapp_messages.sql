-- Enable Row Level Security on whatsapp_messages
-- Run in Supabase SQL Editor AFTER Alembic migration 0009_whatsapp_messages.

ALTER TABLE whatsapp_messages ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Business members manage whatsapp messages"
  ON whatsapp_messages FOR ALL
  USING (public.is_business_member(business_id))
  WITH CHECK (public.is_business_member(business_id));
