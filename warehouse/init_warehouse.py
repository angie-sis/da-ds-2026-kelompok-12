from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

WAREHOUSE_DIR = ROOT / "warehouse"
DB_PATH = WAREHOUSE_DIR / "farmscope.duckdb"
SCHEMA_PATH = WAREHOUSE_DIR / "schema.sql"

WAREHOUSE_DIR.mkdir(exist_ok=True)

conn = duckdb.connect(str(DB_PATH))

schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
conn.execute(schema_sql)

print("Database FarmScope berhasil dibuat!")

tables = conn.execute("""
    SHOW TABLES
""").fetchall()

print("\nDaftar tabel:")
for table in tables:
    print("-", table[0])

conn.close()
