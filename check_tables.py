from dotenv import load_dotenv
import os
from sqlalchemy import create_engine, text

load_dotenv(override=True)

engine = create_engine(os.environ["DATABASE_URL"])

with engine.connect() as connection:
    query = text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name
    """)

    rows = connection.execute(query).fetchall()

    print("PUBLIC TABLES:")

    for row in rows:
        print(row[0])

engine.dispose()