import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

url = URL.create(
    "mssql+pyodbc",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_SERVER"],
    port=1433,
    database="master",   # connect to master first, to check access to NHA_5_S2_105
    query={
        "driver": "ODBC Driver 18 for SQL Server",
        "TrustServerCertificate": "yes",
        "Encrypt": "yes",
    },
)
engine = create_engine(url)

with engine.connect() as c:
    print("Logged in as:", c.execute(text("SELECT SUSER_NAME()")).scalar())
    rows = c.execute(text(
        "SELECT name, HAS_DBACCESS(name) AS can_access "
        "FROM sys.databases WHERE name LIKE '%NHA%'"
    )).fetchall()
    print("Databases:", rows)