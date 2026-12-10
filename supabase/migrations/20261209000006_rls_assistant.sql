-- Enable Row Level Security on assistant_conversations and assistant_messages
-- Run in Supabase SQL Editor AFTER Alembic migration 0008_assistant_conversations.

ALTER TABLE assistant_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE assistant_messages ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users manage own assistant conversations"
  ON assistant_conversations FOR ALL
  USING (
    public.is_business_member(business_id)
    AND EXISTS (
      SELECT 1 FROM public.business_users bu
      WHERE bu.id = business_user_id AND bu.auth_user_id = auth.uid()
    )
  )
  WITH CHECK (
    public.is_business_member(business_id)
    AND EXISTS (
      SELECT 1 FROM public.business_users bu
      WHERE bu.id = business_user_id AND bu.auth_user_id = auth.uid()
    )
  );

CREATE POLICY "Users manage own assistant messages"
  ON assistant_messages FOR ALL
  USING (
    public.is_business_member(business_id)
    AND EXISTS (
      SELECT 1
      FROM public.assistant_conversations c
      JOIN public.business_users bu ON bu.id = c.business_user_id
      WHERE c.id = conversation_id AND bu.auth_user_id = auth.uid()
    )
  )
  WITH CHECK (
    public.is_business_member(business_id)
    AND EXISTS (
      SELECT 1
      FROM public.assistant_conversations c
      JOIN public.business_users bu ON bu.id = c.business_user_id
      WHERE c.id = conversation_id AND bu.auth_user_id = auth.uid()
    )
  );
