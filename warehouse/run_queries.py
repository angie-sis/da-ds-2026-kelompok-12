from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "warehouse" / "farmscope.duckdb"
SQL_PATH = ROOT / "warehouse" / "queries.sql"

if not DB_PATH.exists():
    raise FileNotFoundError(f"Database tidak ditemukan: {DB_PATH}")

if not SQL_PATH.exists():
    raise FileNotFoundError(f"File SQL tidak ditemukan: {SQL_PATH}")

conn = duckdb.connect(str(DB_PATH), read_only=True)

print("Database FarmScope berhasil dibuka!")

sql_content = SQL_PATH.read_text(encoding="utf-8")

queries = [
    query.strip()
    for query in sql_content.split(";")
    if query.strip()
]

for i, query in enumerate(queries, start=1):

    print("\n" + "=" * 60)
    print(f"HASIL QUERY {i}")
    print("=" * 60)

    try:
        result = conn.execute(query).fetchdf()

        if result.empty:
            print("Tidak ada data yang ditemukan.")
        else:
            print(result.to_string(index=False))

    except Exception as e:
        print(f"Query gagal dijalankan: {e}")

conn.close()

print("\n" + "=" * 60)
print("SELURUH QUERY SELESAI DIJALANKAN!")
print("=" * 60)
