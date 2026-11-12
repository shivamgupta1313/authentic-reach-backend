from dotenv import load_dotenv
import os
from sqlalchemy import create_engine, text

load_dotenv(override=True)
engine = create_engine(os.environ["DATABASE_URL"])

with engine.connect() as conn:
    query = text("""
        SELECT table_name, column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name IN ('profiles', 'social_media_data')
        ORDER BY table_name, ordinal_position
    """)

    for row in conn.execute(query):
        print(row)

engine.dispose()