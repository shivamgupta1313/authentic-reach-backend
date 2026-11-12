-- Authentic Reach — Supabase / PostgreSQL schema
-- Run in Supabase SQL Editor after creating the project.
-- Auth users live in auth.users (managed by Supabase Auth).

-- Profiles (1:1 with auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT UNIQUE NOT NULL,
  full_name TEXT NOT NULL DEFAULT '',
  notify_email BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Social media performance records (user-scoped)
CREATE TABLE IF NOT EXISTS public.social_media_data (
  id BIGSERIAL PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  platform TEXT NOT NULL,
  post_name TEXT NOT NULL,
  campaign_name TEXT DEFAULT '',
  date DATE NOT NULL,
  content_type TEXT NOT NULL,
  engagement_type TEXT NOT NULL CHECK (engagement_type IN ('Organic', 'Paid')),
  reach INTEGER NOT NULL DEFAULT 0 CHECK (reach >= 0),
  impressions INTEGER NOT NULL DEFAULT 0 CHECK (impressions >= 0),
  likes INTEGER NOT NULL DEFAULT 0 CHECK (likes >= 0),
  comments INTEGER NOT NULL DEFAULT 0 CHECK (comments >= 0),
  shares INTEGER NOT NULL DEFAULT 0 CHECK (shares >= 0),
  clicks INTEGER NOT NULL DEFAULT 0 CHECK (clicks >= 0),
  conversions INTEGER NOT NULL DEFAULT 0 CHECK (conversions >= 0),
  ad_spend DOUBLE PRECISION NOT NULL DEFAULT 0 CHECK (ad_spend >= 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_social_user ON public.social_media_data(user_id);
CREATE INDEX IF NOT EXISTS idx_social_date ON public.social_media_data(date);
CREATE INDEX IF NOT EXISTS idx_social_platform ON public.social_media_data(platform);
CREATE INDEX IF NOT EXISTS idx_social_engagement ON public.social_media_data(engagement_type);

-- Auto-create profile on signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER SET search_path = public
AS $$
BEGIN
  INSERT INTO public.profiles (id, email, full_name)
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'full_name', '')
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Row Level Security
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.social_media_data ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users read own profile"
  ON public.profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users update own profile"
  ON public.profiles FOR UPDATE
  USING (auth.uid() = id);

CREATE POLICY "Users read own social data"
  ON public.social_media_data FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users insert own social data"
  ON public.social_media_data FOR INSERT
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users update own social data"
  ON public.social_media_data FOR UPDATE
  USING (auth.uid() = user_id);

CREATE POLICY "Users delete own social data"
  ON public.social_media_data FOR DELETE
  USING (auth.uid() = user_id);

-- Service role (Flask with service key) bypasses RLS by design.
-- Application code still filters by user_id for defense in depth.
