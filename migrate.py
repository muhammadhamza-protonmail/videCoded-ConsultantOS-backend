from sqlalchemy import create_engine, text
from core.config import settings

def run_migrations():
    print(f"Connecting to {settings.DATABASE_URL}...")
    engine = create_engine(settings.DATABASE_URL)
    
    with engine.connect() as conn:
        print("Adding is_public and share_code columns to form_templates...")
        try:
            conn.execute(text("ALTER TABLE form_templates ADD COLUMN is_public BOOLEAN DEFAULT FALSE"))
            print("Added is_public")
        except Exception as e:
            print(f"Skipping is_public (likely already exists): {e}")

        try:
            conn.execute(text("ALTER TABLE form_templates ADD COLUMN share_code VARCHAR(50) UNIQUE"))
            print("Added share_code")
        except Exception as e:
            print(f"Skipping share_code (likely already exists): {e}")

        try:
            conn.execute(text("CREATE INDEX ix_form_templates_share_code ON form_templates (share_code)"))
            print("Created index on share_code")
        except Exception as e:
            print(f"Skipping index (likely already exists): {e}")

        print("Making assignments.client_id nullable...")
        try:
            conn.execute(text("ALTER TABLE assignments ALTER COLUMN client_id DROP NOT NULL"))
            print("Updated client_id to be nullable")
        except Exception as e:
            print(f"Error updating client_id: {e}")

        conn.commit()
    print("Migration complete!")

if __name__ == "__main__":
    run_migrations()
