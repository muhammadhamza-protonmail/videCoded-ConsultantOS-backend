import psycopg2
import sys

try:
    conn = psycopg2.connect("postgresql://postgres:factory123@127.0.0.1:5432/Consultants")
    print("Connection successful")
    conn.close()
except Exception as e:
    print(f"Connection failed: {e}")
    sys.exit(1)
