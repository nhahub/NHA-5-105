from pathlib import Path
import csv
import pyarrow.parquet as pq

folder = Path(r"D:\NHA-5-105\datasets\merged datasets")
out_file = Path(r"D:\NHA-5-105\columns_report.csv")

rows = []
for f in sorted(folder.glob("*.parquet")):
    pf = pq.ParquetFile(f)
    schema = pf.schema_arrow

    # أول 3 صفوف بس كمثال
    sample = next(pf.iter_batches(batch_size=3)).to_pylist()

    print(f"\n=== {f.name} | {pf.metadata.num_rows:,} rows | {len(schema)} columns ===")
    for field in schema:
        examples = [str(r[field.name]) for r in sample if r[field.name] is not None]
        example = " | ".join(examples[:2])[:60]
        print(f"{field.name:40} {str(field.type):15} {example}")
        rows.append([f.name, field.name, str(field.type), example, ""])

with open(out_file, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh)
    w.writerow(["file", "column", "type", "example", "keep? (y/n)"])
    w.writerows(rows)

print("\nSaved:", out_file)