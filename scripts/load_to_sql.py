import os, glob, re, urllib.parse
import pyarrow.parquet as pq
from sqlalchemy import create_engine, text

conn = urllib.parse.quote_plus(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={os.environ['DB_SERVER']},1433;"
    f"DATABASE={os.environ['DB_NAME']};"
    f"UID={os.environ['DB_USER']};PWD={os.environ['DB_PASSWORD']};"
    "TrustServerCertificate=yes;Encrypt=yes"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={conn}", fast_executemany=True)

# Small table that tracks files already loaded (prevents duplicate loads)
with engine.begin() as c:
    c.execute(text("""
        IF OBJECT_ID('dbo.loaded_files') IS NULL
        CREATE TABLE dbo.loaded_files (file_path NVARCHAR(400) PRIMARY KEY, loaded_at DATETIME DEFAULT GETDATE())
    """))
    done = {r[0] for r in c.execute(text("SELECT file_path FROM dbo.loaded_files"))}

for path in sorted(glob.glob("datasets/*/*/*.parquet")):
    if path in done:
        continue
    _, year, category, fname = path.replace("\\", "/").split("/")
    m = re.search(r"_(\d{6})_", fname)
    period = m.group(1) if m else None

    # Read the parquet file in batches to keep memory usage low
    pf = pq.ParquetFile(path)
    for batch in pf.iter_batches(batch_size=50_000):
        df = batch.to_pandas()
        df["source_file"] = fname
        df["period"] = period
        df.to_sql(category.lower(), engine, schema="dbo",
                  if_exists="append", index=False, chunksize=5000)

    # Mark the file as loaded
    with engine.begin() as c:
        c.execute(text("INSERT INTO dbo.loaded_files (file_path) VALUES (:p)"), {"p": path})
    print("loaded", path)