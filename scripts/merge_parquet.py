import warnings
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

warnings.filterwarnings("ignore")

root = Path(r"D:\NHA-5-105\datasets")
out = Path(r"D:\NHA-5-105\merged")
out.mkdir(exist_ok=True)

for kind in ["Accessions", "Employment", "Separations"]:
    files = sorted(root.glob(f"*/{kind}/*.parquet"))
    target = out / f"{kind.lower()}.parquet"
    writer = None
    schema = None
    rows = 0

    # اتجمع أسماء الأعمدة من كل الملفات (لو سنة فيها أعمدة مختلفة)
    all_cols = []
    for f in files:
        for c in pq.ParquetFile(f).schema_arrow.names:
            if c not in all_cols:
                all_cols.append(c)

    for f in files:
        df = pd.read_parquet(f)
        period = f.stem.split("_")[1]  # مثال: 202201
        df["period"] = pd.to_datetime(period + "01", format="%Y%m%d")
        df = df.reindex(columns=all_cols + ["period"])

        # الأعمدة النصية كلها string عشان الـ schema يفضل ثابت
        for c in df.columns:
            if c != "period" and not pd.api.types.is_numeric_dtype(df[c]):
                df[c] = df[c].astype("string")

        table = pa.Table.from_pandas(df, preserve_index=False)

        if writer is None:
            schema = table.schema
            writer = pq.ParquetWriter(target, schema, compression="snappy")
        else:
            table = table.cast(schema, safe=False)

        writer.write_table(table)
        rows += len(df)
        del df, table

    if writer:
        writer.close()
    print(kind, rows, flush=True)