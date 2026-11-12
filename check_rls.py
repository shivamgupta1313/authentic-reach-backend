from dotenv import load_dotenv
import os
from sqlalchemy import create_engine, text

load_dotenv(override=True)
engine = create_engine(os.environ["DATABASE_URL"])

with engine.connect() as conn:
    query = text("""
        SELECT
            tablename,
            policyname,
            cmd,
            qual,
            with_check
        FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename IN ('profiles', 'social_media_data')
        ORDER BY tablename, policyname
    """)

    print("RLS POLICY CONDITIONS:")

    for row in conn.execute(query):
        print("\\nTable:", row[0])
        print("Policy:", row[1])
        print("Command:", row[2])
        print("USING:", row[3])
        print("WITH CHECK:", row[4])

engine.dispose()