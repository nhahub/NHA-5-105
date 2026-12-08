
# OPM Federal Workforce Data Pipeline & BI Analytics

An end-to-end, reproducible data engineering and business intelligence pipeline that collects U.S. Office of Personnel Management (OPM) federal workforce datasets (**Employment**, **Accessions**, and **Separations**) from **January 2022 to August 2026**, profiles and cleans **~125.49M raw records**, stages them in a fault-tolerant **SQL Server** batch-loading architecture, aggregates them for analytical performance, and delivers executive workforce insights through an interactive **Power BI** dashboard.

# OPM Federal Workforce Data Pipeline & BI Analytics

An end-to-end, reproducible data engineering and business intelligence pipeline that collects U.S. Office of Personnel Management (OPM) federal workforce datasets (**Employment**, **Accessions**, and **Separations**) from **January 2022 to August 2026**, profiles and cleans **~125.49M raw records**, stages them in a fault-tolerant **SQL Server** batch-loading architecture, aggregates them for analytical performance, and delivers executive workforce insights through an interactive **Power BI** dashboard.

- **Source:** [data.opm.gov API](https://data.opm.gov/get-data/api-access)
- **Coverage:** January 2022 – August 2026 (56 months per dataset, 168 Parquet files total)
- **Team:** NHA-5 (S2-105)

---

## Table of Contents

1. [Project Overview &amp; Business Questions](#1-project-overview--business-questions)
2. [End-to-End Architecture](#2-end-to-end-architecture)
3. [Data Source &amp; Scale](#3-data-source--scale)
4. [Repository Structure](#4-repository-structure)
5. [Automated Ingestion (GitHub Actions)](#5-automated-ingestion-github-actions)
6. [Data Profiling &amp; Cleaning Rules](#6-data-profiling--cleaning-rules)
7. [SQL Server Infrastructure &amp; Batch Loading](#7-sql-server-infrastructure--batch-loading)
8. [BI Aggregation &amp; Power Query](#8-bi-aggregation--power-query)
9. [Star Schema Data Model](#9-star-schema-data-model)
10. [DAX Measures &amp; Calculated Columns](#10-dax-measures--calculated-columns)
11. [Power BI Dashboard Structure](#11-power-bi-dashboard-structure)
12. [Key Observations &amp; Business Insights](#12-key-observations--business-insights)
13. [Running Locally &amp; Verification](#13-running-locally--verification)
14. [Design Decisions](#14-design-decisions)
15. [Troubleshooting &amp; Security](#15-troubleshooting--security)
16. [Limitations &amp; Next Steps](#16-limitations--next-steps)

---

## 1. Project Overview & Business Questions

### What This Pipeline Does

1. **Ingests:** Automatically pulls monthly Parquet files from the public OPM API via GitHub Actions without relying on local disk space or bandwidth.
2. **Profiles & Cleans:** Applies 20 documented cleaning rules using Python (`Pandas` & `DuckDB`), generating a 210-field Data Dictionary and interactive HTML profiling reports.
3. **Stages in SQL Server:** Loads cleaned datasets into a relational SQL Server staging database (`NHA_5_S2_105.hana_opm`) using a checkpoint-driven, lease-coordinated batch loader.
4. **Aggregates for BI:** Compresses the 123M-row `Employment` dataset down to ~12M rows across 8 core analytical dimensions without losing numerical precision.
5. **Models & Visualizes:** Connects cleaned and aggregated Parquet datasets into a 9-dimension **Star Schema** in Power BI across 4 executive report pages.

### Core Business Questions Answered

- **Workforce Size & Growth (`Overview` & `Employment`):** Is the federal workforce expanding or shrinking between 2022 and 2026, what is the cumulative net change (`Net Change`), and which agencies hold the largest headcount?
- **Attrition, Turnover & Exits (`Separations`):** What are the monthly and annual turnover rates (`Turnover %`), which agencies experience the highest attrition, what drives exits, and how heavily did the **Deferred Resignation Program (`DRP`)** impact 2025 separations?
- **Tenure & Early-Career Retention (`Separations`):** At what career stage do employees leave—is attrition higher among new hires (`Under 1` year) or retirement-eligible staff (`20+` years)?
- **Hiring Efficiency & Seasonality (`Accessions`):** Are agencies hiring fast enough to replace exits (`Hire to Separation Ratio`), what are the primary hiring sources and target age brackets, and when did hiring freezes occur?
- **Demographic & Retirement Risk (`Employment`):** What is the occupational and supervisory composition of the workforce, and how exposed are agencies to upcoming retirements (`Pct 55+`)?

---

## 2. End-to-End Architecture

```mermaid
flowchart LR
  A["OPM Public API<br/>data.opm.gov"] --> B["GitHub Actions<br/>fetch_to_repo.py + clean_lib.py"]
  B --> C[("Git Repository<br/>datasets/year/Type (Parquet)")]
  C --> D["SQL Server Staging<br/>NHA_5_S2_105.hana_opm (5K Batches)"]
  C --> E["BI Pre-Aggregation<br/>DuckDB + aggregate_employment.py"]
  E --> F["Power BI Star Schema<br/>3 Facts + 9 Dimensions + DAX"]
```

---

## 3. Data Source & Scale

The pipeline queries the public OPM REST API (no API key required):

- **List files:** `GET https://data.opm.gov/api/v1/files/{dataset}?current=true&year={YYYY}`
- **Download file:** `GET https://data.opm.gov/api/v1/files/{dataset}/{year}/{month}/{version}/download`

| Dataset                   | Description                                                 | Raw Size / Month | Raw Records (56 Mos)   | Cleaned Records        |
| :------------------------ | :---------------------------------------------------------- | :--------------- | :--------------------- | :--------------------- |
| **`employment`**  | Monthly snapshot of the entire federal workforce            | 26 MB – 75 MB   | 123,078,484            | 119,026,386            |
| **`accessions`**  | Entries into federal service (new hires, transfers in)      | 60 KB – 1 MB    | 1,167,556              | 1,063,537              |
| **`separations`** | Exits from federal service (quits, retirements, DRP)        | 100 KB – 4 MB   | 1,240,407              | ~1,240,407             |
| **Total**           | **168 Monthly Parquet Files (210 Documented Fields)** | —               | **~125,486,447** | **~121,330,330** |

---

## 4. Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── fetch-to-repo.yml           # Automated ingestion, cleaning, and commit pipeline
├── datasets/
│   └── <year>/<Type>/<type>_<YYYYMM>_<version>.parquet
├── docs/                               # Data Dictionary (210 fields), profiling reports, proposals
├── Power Bi/
│   ├── power.pbip                      # Power BI Project file (Report + SemanticModel)
│   └── opm_theme.json                  # Custom report color palette and styling
├── Presentation/
│   └── Data Analysts Presentation.pptx # 19-slide executive & technical presentation
├── scripts/
│   ├── ingestion/
│   │   ├── fetch_to_repo.py            # Incremental API downloader
│   │   └── clean_lib.py                # Shared 20-rule cleaning library
│   ├── sql/
│   │   ├── connection.py               # ODBC Driver 18 SQL Server connection handler
│   │   ├── data_loader.py              # Checkpoint-driven 5,000-row batch loader
│   │   ├── load_separations_only.py    # Targeted dataset ingestion script
│   │   └── check_loading_leases.py     # Worker lock & lease expiration monitor
│   └── analytics/
│       └── aggregate_employment.py     # Pre-aggregation script for Power BI performance
├── columns_report.csv
├── requirements.txt
├── .gitattributes
├── .gitignore
├── LICENSE
└── README.md
```

---

## 5. Automated Ingestion (GitHub Actions)

Workflow `.github/workflows/fetch-to-repo.yml` ("Fetch OPM data to repo") runs on GitHub servers via **Actions → Run workflow** with three inputs: `dataset`, `years` (`2022-2026`), and `months` (`1-12`, `1-6`, `7-12`).

- **Incremental Execution:** Existing files are skipped automatically, making re-runs fast and idempotent.
- **File Size Guardrail:** Fails the workflow if any Parquet file exceeds **95 MB** (preventing GitHub's 100 MB push rejection).
- **Batched Commits:** Compresses outputs using `zstd` and commits one year per push (`Employment` is split into `1-6` and `7-12` runs due to file size).

### Recommended Run Order

| Run     | Dataset         | Years              | Months                 |
| :------ | :-------------- | :----------------- | :--------------------- |
| 1       | `accessions`  | `2022-2026`      | `1-12`               |
| 2       | `separations` | `2022-2026`      | `1-12`               |
| 3 – 12 | `employment`  | One year at a time | `1-6`, then `7-12` |

---

## 6. Data Profiling & Cleaning Rules

All datasets pass through `clean(df, meta)` in `scripts/ingestion/clean_lib.py` and are profiled using **Pandas**, **DuckDB**, and **Plotly** (covering 190 categorical and 8 numerical profiles):

| Rule Category                           | Implementation Detail                                                                                                                                                                                         |
| :-------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Column & Text Standardization** | Lowercased column names, non-alphanumeric characters replaced with `_`, leading/trailing whitespace trimmed.                                                                                                |
| **Placeholders & Redactions**     | `INVALID`, `*`, `REDACTED`, and empty strings converted to `NULL` (case-insensitive).                                                                                                                 |
| **Valid Unknowns**                | `UNKNOWN` is preserved as-is because it represents an explicit source category.                                                                                                                             |
| **Code Preservation**             | All `*_code` fields and `grade` are kept as **Text** to preserve leading zeros (e.g., series `0545`, grade `05`).                                                                               |
| **Numeric & Date Casting**        | `count` cast to `Int64`; `annualized_adjusted_basic_pay` and `length_of_service_years` to `Float64`; dates parsed cleanly (`appointment_not_to_exceed_date`, `service_computation_date_leave`). |
| **Traceability**                  | Added `data_year`, `data_month`, and `source_file` metadata columns to every row.                                                                                                                       |
| **Version Selection**             | Selected the highest available file version (`current=true`) per month without mixing versions.                                                                                                             |
| **No Deduplication**              | Identical rows are **kept**—the source has no `employee_id`, so identical attribute rows represent distinct individuals.                                                                             |

---

## 7. SQL Server Infrastructure & Batch Loading

### Database & Schema Configuration

- **Instance:** SQL Server 2019 (`v15.0.2000.5`) | **Database:** `NHA_5_S2_105` | **Schema:** `hana_opm`
- **Connectivity:** Configured `ODBC Driver 18` (`Encrypt=yes`, `TrustServerCertificate=yes`, `ApplicationIntent=ReadOnly` validation) and restored `MULTI_USER` concurrency from `SINGLE_USER` lock states.

### Relational Tables in `hana_opm`

| Table                      | Columns | Role                                                                          |
| :------------------------- | :------ | :---------------------------------------------------------------------------- |
| **`Employment`**   | 84      | 83 Parquet columns + SQL Server `Identity` primary key                      |
| **`Accessions`**   | 93      | 92 Parquet columns + `Identity` column (`source_file` as `VARCHAR(60)`) |
| **`Separations`**  | 91      | 90 Parquet columns + `Identity` column                                      |
| **`load_control`** | 16      | Metadata table tracking ingestion state, checkpoints, and worker locks        |

### Fault-Tolerant Batch Loading (`scripts/sql/`)

- **Batch Processing:** Streams records in **5,000-row default batches** via `data_loader.py`, handling `pd.NA` → `None` conversion, `VARCHAR` length checks, and strict column ordering.
- **Checkpoint & Lease Governance (`load_control`):**
  - Enforces `UNIQUE (source_file, dataset)` and status `CHECK` constraints (including `PARTIAL`).
  - Tracks `worker_id`, `lock_token`, `lease_expires_at`, committed row counts, and batch checkpoints so interrupted runs resume cleanly without duplicating committed batches.
- **Current Migration Progress:**
  - **`Accessions`:** **876,075** committed rows (**39 / 56** files).
  - **`Separations`:** **501,517** committed rows (**24 / 56** files).
  - *Note:* Migration paused due to a network timeout (`SQLSTATE 08001 – Error 64` on `196.221.145.204:1433`); all committed checkpoints are preserved for immediate resumption.
- **Scope Distinction:** Current SQL work covers relational staging infrastructure and batch ingestion; SQL-layer Gold Star Schema / Stored Procedures are planned next steps while analytical modeling runs in Power BI.

---

## 8. BI Aggregation & Power Query

1. **Pre-Aggregation (`aggregate_employment.py`):**
   - Groups `Employment` (~123M rows) across 8 core dimensions (`agency`, `age_bracket`, `education_level_bracket`, `occupational_category`, `supervisory_status`, `work_schedule`, `veteran_indicator`, `duty_station_state`) and pre-calculates sums for `count`, `pay_total`, `pay_count`, and `los_total`.
   - Reduces table size by **~90%** to **~12M rows** (`employment_agg.parquet`) with 100% mathematical accuracy.
2. **Power Query Transformations:**
   - Loads `Employment` (aggregated), `Accessions` (23 core columns), and `Separations` (22 core columns; excludes `duty_station_state` as it is completely `NULL` in the source).
   - Generates a unified `period` date column (first day of each month) and enforces strict data types.

---

## 9. Star Schema Data Model

The Power BI semantic model follows a **Star Schema** with **26 One-to-Many (`1:*`)**, single-direction relationships. Fact tables never connect directly to each other; all cross-filtering flows through 9 shared dimension tables:

- **`DimDate`:** Full calendar table (`2022–2026`) marked as the official Date Table (`Year`, `Month No`, `Month` sorted by `Month No`, and `Year-Month` sorted by `YearMonthKey`).
- **8 Unified DAX Dimensions:** Built via `DISTINCT(FILTER(UNION(...), NOT ISBLANK(...)))` across the fact tables:
  - `DimAgency`, `DimAgeBracket`, `DimEducation`, `DimOccupationalCategory`, `DimSupervisoryStatus`, `DimWorkSchedule`, `DimVeteran`, and `DimState` *(linked to `Employment` and `Accessions` only)*.

---

## 10. DAX Measures & Calculated Columns

### Calculated Columns

- `Service Band` *(Separations)*: Groups `length_of_service_years` into 6 ordered tenure brackets (`1) Under 1` through `6) 20+`).
- `YearMonthKey` *(DimDate)*: Integer key (`YYYYMM`) for chronological axis sorting.

### Core DAX Measures

- **Workforce & Movement:**
  - `Headcount`: Point-in-time snapshot pulling the latest available month in the active filter context (`MAX(Employment[period])`) rather than summing across months.
  - `Avg Headcount`, `Headcount Prev Year`, `Headcount YoY %`
  - `Accessions`, `Separations`, `Net Change` (`[Accessions] - [Separations]`), `Hire to Separation Ratio`
- **Turnover & Special Exits:**
  - `Turnover %`, `Annualized Turnover %`, `Avg Monthly Separations`
  - `DRP Separations` & `DRP Share %`: Isolates exits linked to the Deferred Resignation Program (`drp_indicator = "Y"`).
- **Demographics & Compensation:**
  - `Pct 55+` (retirement eligibility risk), `Veteran %`, `Avg Service Years`
  - `Avg Pay`, `Avg Pay New Hires`, and `Pay Gap New Hires vs All`

---

## 11. Power BI Dashboard Structure

The Power BI report (`Power Bi/power.pbip`) opens with an interactive **Executive Workforce Intelligence Portal (`Home Page`)** linking via button navigation to **4 analytical report pages**:

1. **`Overview` (`Workforce & HR Overview Dashboard`):** Core KPIs (`Headcount`, `Accessions`, `Separations`, `Net Change`, `Turnover %`), `Headcount Trend`, `Turnover Rate Trend`, `Quarterly Net Change`, and `Accessions vs. Separations`.
2. **`Separations` (`Separations & Attrition Analysis`):** Exits by age group, tenure (`Service Band`), top 10 agencies, exit categories (`QUIT`, `RETIREMENT`, etc.), and `Monthly Separations & DRP Share %`.
3. **`Accessions` (`Accessions & Hiring Analysis`):** Top hiring agencies, appointment categories, age distribution, and monthly hiring timeline with `Hire to Separation Ratio`.
4. **`Employment` (`Workforce & Employment Demographics`):** Headcount distribution by age group, occupational category (`ADMINISTRATIVE`, `PROFESSIONAL`, etc.), supervisory status, and top 10 agencies.

---

## 12. Key Observations & Business Insights

### Technical & Data Engineering Takeaways

1. **Anonymized Snapshots Require No Deduplication:** Because there is no `employee_id`, identical rows represent distinct people sharing the same attributes; deduplicating would severely undercount headcount and movements.
2. **Expected vs. Redacted Nulls:** Large shares of `NULL` values stem from source redactions (`REDACTED` for DoD privacy/security) or non-applicable fields (such as blank duty states in `Separations`), rather than pipeline errors.
3. **Point-in-Time Snapshot Logic:** Summing monthly `Employment` rows across a year inflates headcount by 12x; using `MAX(Employment[period])` in DAX ensures accurate end-of-period headcount reporting.

### Key Workforce Findings (Jan 2022 – Aug 2026)

1. **Two Distinct Workforce Eras (Expansion Followed by Contraction):**
   - **2022 – Late 2024:** Steady growth from **2.15M** employees to a peak of **2.31M**.
   - **2025 – August 2026:** Sharp contraction bringing headcount down to **2.02M**, resulting in a cumulative net loss of **-73K** employees.
2. **September 2025 Exit Surge & DRP Impact:**
   - Exits spiked above **100K in a single month** (September 2025).
   - **80%** of September 2025 separations were driven by the **Deferred Resignation Program (`DRP`)**.
3. **2025 Hiring Freeze & Broken Seasonality:**
   - Historical summer hiring peaks (July–August in 2022–2024) broke down in **February–March 2025**, where hiring dropped below **5K/month** before beginning a gradual recovery in 2026.
4. **High Early-Tenure Attrition (`Under 1` Year):**
   - Outside of retirement-age staff (`20+` years of service), new hires with **less than 1 year of tenure (`Under 1`)** represent the second-largest separating group, signaling onboarding and early-retention challenges.
5. **Agency & Occupational Concentration:**
   - **Largest Agency:** The **Department of Veterans Affairs (VA)** leads all federal agencies with **~450K** employees.
   - **Dominant Roles & Hiring Demographics:** `ADMINISTRATIVE` (**37.8%**) and `PROFESSIONAL` (**28.74%**) roles account for two-thirds of the workforce, while new hiring heavily targets the **25–29** age bracket to offset retirement risk in the **55+** cohort.

---

## 13. Running Locally & Verification

### Local Setup

```powershell
git clone [https://github.com/nhahub/NHA-5-105.git](https://github.com/nhahub/NHA-5-105.git)
cd NHA-5-105
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run Incremental Fetch

```powershell
$env:YEAR_FROM = '2022'; $env:YEAR_TO = '2022'
$env:MONTH_FROM = '1';   $env:MONTH_TO = '3'
python scripts/ingestion/fetch_to_repo.py accessions
```

### Run Employment Pre-Aggregation for Power BI

```powershell
python scripts/analytics/aggregate_employment.py
```

### Run SQL Server Batch Loader

```powershell
python scripts/sql/data_loader.py
python scripts/sql/check_loading_leases.py
```

### Verify File Counts

```powershell
Get-ChildItem datasets -Recurse -Filter *.parquet |
  Group-Object { $_.Directory.Parent.Name + '/' + $_.Directory.Name } |
  Select-Object Name, Count
```

*Expected output:* **12 files** per dataset for `2022–2025` and **8 files** per dataset for `2026`.

---

## 14. Design Decisions

| Decision                                  | Rationale                                                                                        |
| :---------------------------------------- | :----------------------------------------------------------------------------------------------- |
| **Parquet over CSV**                | Preserves schema/data types, compresses heavily, and supports columnar reads in DuckDB/Power BI. |
| **Retaining Duplicate Rows**        | No `employee_id` exists; identical rows represent distinct people sharing attributes.          |
| **Checkpoint & Lease SQL Loader**   | Enables safe 5,000-row batch ingestion with automatic recovery after network interruptions.      |
| **Pre-Aggregating `Employment`**  | Cuts row count by ~90% (123M → 12M) for fast Power BI imports without losing metric accuracy.   |
| **Point-in-Time `Headcount` DAX** | Prevents inflated sums when viewing multi-month or annual timeframes.                            |

---

## 15. Troubleshooting & Security

- **Troubleshooting:**
  - `SQLSTATE 08001 – Error 64`: Indicates a remote SQL Server connection drop; re-running `data_loader.py` resumes automatically from the last committed batch in `load_control`.
  - `HTTP 408 / Push Rejected`: Never commit large `datasets/` files from a local machine; use GitHub Actions for dataset commits and exclude `datasets/` when pushing local code/BI updates.
  - `ArrowMemoryError`: Ensure `aggregate_employment.py` runs month-by-month rather than loading all 56 `Employment` files into RAM simultaneously.
- **Security:**
  - No API keys, database passwords, or connection strings are committed to the repository. `.env` and `profiles.yml` are excluded via `.gitignore`.

---

## 16. Limitations & Next Steps

- **Partial 2026 Coverage:** Data runs through **August 2026**; full-year comparisons against 2022–2025 must account for the 8-month window.
- **Source Redactions:** Fields marked `REDACTED` by OPM (notably DoD duty stations/pay and `Separations` states) remain `NULL` and cannot be recovered.
- **No Longitudinal Person Tracking:** Because records are anonymized monthly snapshots/events, individual employee career paths cannot be tracked across months.
- **Planned Enhancements:**
  - Resume SQL Server batch migration once remote connectivity is restored and build Gold-layer Views / Stored Procedures on top of `hana_opm`.
  - Add a monthly `schedule:` cron trigger to `.github/workflows/fetch-to-repo.yml` for hands-free OPM updates.

---

## License

See [LICENSE](LICENSE).

- **Source:** [data.opm.gov API](https://data.opm.gov/get-data/api-access)
- **Coverage:** January 2022 – August 2026 (56 months per dataset, 168 Parquet files total)
- **Team:** NHA-5 (S2-105)

---

## Table of Contents

1. [Project Overview &amp; Business Questions](#1-project-overview--business-questions)
2. [End-to-End Architecture](#2-end-to-end-architecture)
3. [Data Source &amp; Scale](#3-data-source--scale)
4. [Repository Structure](#4-repository-structure)
5. [Automated Ingestion (GitHub Actions)](#5-automated-ingestion-github-actions)
6. [Data Profiling &amp; Cleaning Rules](#6-data-profiling--cleaning-rules)
7. [SQL Server Infrastructure &amp; Batch Loading](#7-sql-server-infrastructure--batch-loading)
8. [BI Aggregation &amp; Power Query](#8-bi-aggregation--power-query)
9. [Star Schema Data Model](#9-star-schema-data-model)
10. [DAX Measures &amp; Calculated Columns](#10-dax-measures--calculated-columns)
11. [Power BI Dashboard Structure](#11-power-bi-dashboard-structure)
12. [Key Observations &amp; Business Insights](#12-key-observations--business-insights)
13. [Running Locally &amp; Verification](#13-running-locally--verification)
14. [Design Decisions](#14-design-decisions)
15. [Troubleshooting &amp; Security](#15-troubleshooting--security)
16. [Limitations &amp; Next Steps](#16-limitations--next-steps)

---

## 1. Project Overview & Business Questions

### What This Pipeline Does

1. **Ingests:** Automatically pulls monthly Parquet files from the public OPM API via GitHub Actions without relying on local disk space or bandwidth.
2. **Profiles & Cleans:** Applies 20 documented cleaning rules using Python (`Pandas` & `DuckDB`), generating a 210-field Data Dictionary and interactive HTML profiling reports.
3. **Stages in SQL Server:** Loads cleaned datasets into a relational SQL Server staging database (`NHA_5_S2_105.hana_opm`) using a checkpoint-driven, lease-coordinated batch loader.
4. **Aggregates for BI:** Compresses the 123M-row `Employment` dataset down to ~12M rows across 8 core analytical dimensions without losing numerical precision.
5. **Models & Visualizes:** Connects cleaned and aggregated Parquet datasets into a 9-dimension **Star Schema** in Power BI across 4 executive report pages.

### Core Business Questions Answered

- **Workforce Size & Growth (`Overview` & `Employment`):** Is the federal workforce expanding or shrinking between 2022 and 2026, what is the cumulative net change (`Net Change`), and which agencies hold the largest headcount?
- **Attrition, Turnover & Exits (`Separations`):** What are the monthly and annual turnover rates (`Turnover %`), which agencies experience the highest attrition, what drives exits, and how heavily did the **Deferred Resignation Program (`DRP`)** impact 2025 separations?
- **Tenure & Early-Career Retention (`Separations`):** At what career stage do employees leave—is attrition higher among new hires (`Under 1` year) or retirement-eligible staff (`20+` years)?
- **Hiring Efficiency & Seasonality (`Accessions`):** Are agencies hiring fast enough to replace exits (`Hire to Separation Ratio`), what are the primary hiring sources and target age brackets, and when did hiring freezes occur?
- **Demographic & Retirement Risk (`Employment`):** What is the occupational and supervisory composition of the workforce, and how exposed are agencies to upcoming retirements (`Pct 55+`)?

---

## 2. End-to-End Architecture

```mermaid
flowchart LR
  A["OPM Public API<br/>data.opm.gov"] --> B["GitHub Actions<br/>fetch_to_repo.py + clean_lib.py"]
  B --> C[("Git Repository<br/>datasets/year/Type (Parquet)")]
  C --> D["SQL Server Staging<br/>NHA_5_S2_105.hana_opm (5K Batches)"]
  C --> E["BI Pre-Aggregation<br/>DuckDB + aggregate_employment.py"]
  E --> F["Power BI Star Schema<br/>3 Facts + 9 Dimensions + DAX"]
```

---

## 3. Data Source & Scale

The pipeline queries the public OPM REST API (no API key required):

- **List files:** `GET https://data.opm.gov/api/v1/files/{dataset}?current=true&year={YYYY}`
- **Download file:** `GET https://data.opm.gov/api/v1/files/{dataset}/{year}/{month}/{version}/download`

| Dataset                   | Description                                                 | Raw Size / Month | Raw Records (56 Mos)   | Cleaned Records        |
| :------------------------ | :---------------------------------------------------------- | :--------------- | :--------------------- | :--------------------- |
| **`employment`**  | Monthly snapshot of the entire federal workforce            | 26 MB – 75 MB   | 123,078,484            | 119,026,386            |
| **`accessions`**  | Entries into federal service (new hires, transfers in)      | 60 KB – 1 MB    | 1,167,556              | 1,063,537              |
| **`separations`** | Exits from federal service (quits, retirements, DRP)        | 100 KB – 4 MB   | 1,240,407              | ~1,240,407             |
| **Total**           | **168 Monthly Parquet Files (210 Documented Fields)** | —               | **~125,486,447** | **~121,330,330** |

---

## 4. Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── fetch-to-repo.yml           # Automated ingestion, cleaning, and commit pipeline
├── datasets/
│   └── <year>/<Type>/<type>_<YYYYMM>_<version>.parquet
├── docs/                               # Data Dictionary (210 fields), profiling reports, proposals
├── Power Bi/
│   ├── power.pbip                      # Power BI Project file (Report + SemanticModel)
│   └── opm_theme.json                  # Custom report color palette and styling
├── Presentation/
│   └── Data Analysts Presentation.pptx # 19-slide executive & technical presentation
├── scripts/
│   ├── ingestion/
│   │   ├── fetch_to_repo.py            # Incremental API downloader
│   │   └── clean_lib.py                # Shared 20-rule cleaning library
│   ├── sql/
│   │   ├── connection.py               # ODBC Driver 18 SQL Server connection handler
│   │   ├── data_loader.py              # Checkpoint-driven 5,000-row batch loader
│   │   ├── load_separations_only.py    # Targeted dataset ingestion script
│   │   └── check_loading_leases.py     # Worker lock & lease expiration monitor
│   └── analytics/
│       └── aggregate_employment.py     # Pre-aggregation script for Power BI performance
├── columns_report.csv
├── requirements.txt
├── .gitattributes
├── .gitignore
├── LICENSE
└── README.md
```

---

## 5. Automated Ingestion (GitHub Actions)

Workflow `.github/workflows/fetch-to-repo.yml` ("Fetch OPM data to repo") runs on GitHub servers via **Actions → Run workflow** with three inputs: `dataset`, `years` (`2022-2026`), and `months` (`1-12`, `1-6`, `7-12`).

- **Incremental Execution:** Existing files are skipped automatically, making re-runs fast and idempotent.
- **File Size Guardrail:** Fails the workflow if any Parquet file exceeds **95 MB** (preventing GitHub's 100 MB push rejection).
- **Batched Commits:** Compresses outputs using `zstd` and commits one year per push (`Employment` is split into `1-6` and `7-12` runs due to file size).

### Recommended Run Order

| Run     | Dataset         | Years              | Months                 |
| :------ | :-------------- | :----------------- | :--------------------- |
| 1       | `accessions`  | `2022-2026`      | `1-12`               |
| 2       | `separations` | `2022-2026`      | `1-12`               |
| 3 – 12 | `employment`  | One year at a time | `1-6`, then `7-12` |

---

## 6. Data Profiling & Cleaning Rules

All datasets pass through `clean(df, meta)` in `scripts/ingestion/clean_lib.py` and are profiled using **Pandas**, **DuckDB**, and **Plotly** (covering 190 categorical and 8 numerical profiles):

| Rule Category                           | Implementation Detail                                                                                                                                                                                         |
| :-------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Column & Text Standardization** | Lowercased column names, non-alphanumeric characters replaced with `_`, leading/trailing whitespace trimmed.                                                                                                |
| **Placeholders & Redactions**     | `INVALID`, `*`, `REDACTED`, and empty strings converted to `NULL` (case-insensitive).                                                                                                                 |
| **Valid Unknowns**                | `UNKNOWN` is preserved as-is because it represents an explicit source category.                                                                                                                             |
| **Code Preservation**             | All `*_code` fields and `grade` are kept as **Text** to preserve leading zeros (e.g., series `0545`, grade `05`).                                                                               |
| **Numeric & Date Casting**        | `count` cast to `Int64`; `annualized_adjusted_basic_pay` and `length_of_service_years` to `Float64`; dates parsed cleanly (`appointment_not_to_exceed_date`, `service_computation_date_leave`). |
| **Traceability**                  | Added `data_year`, `data_month`, and `source_file` metadata columns to every row.                                                                                                                       |
| **Version Selection**             | Selected the highest available file version (`current=true`) per month without mixing versions.                                                                                                             |
| **No Deduplication**              | Identical rows are **kept**—the source has no `employee_id`, so identical attribute rows represent distinct individuals.                                                                             |

---

## 7. SQL Server Infrastructure & Batch Loading

### Database & Schema Configuration

- **Instance:** SQL Server 2019 (`v15.0.2000.5`) | **Database:** `NHA_5_S2_105` | **Schema:** `hana_opm`
- **Connectivity:** Configured `ODBC Driver 18` (`Encrypt=yes`, `TrustServerCertificate=yes`, `ApplicationIntent=ReadOnly` validation) and restored `MULTI_USER` concurrency from `SINGLE_USER` lock states.

### Relational Tables in `hana_opm`

| Table                      | Columns | Role                                                                          |
| :------------------------- | :------ | :---------------------------------------------------------------------------- |
| **`Employment`**   | 84      | 83 Parquet columns + SQL Server `Identity` primary key                      |
| **`Accessions`**   | 93      | 92 Parquet columns + `Identity` column (`source_file` as `VARCHAR(60)`) |
| **`Separations`**  | 91      | 90 Parquet columns + `Identity` column                                      |
| **`load_control`** | 16      | Metadata table tracking ingestion state, checkpoints, and worker locks        |

### Fault-Tolerant Batch Loading (`scripts/sql/`)

- **Batch Processing:** Streams records in **5,000-row default batches** via `data_loader.py`, handling `pd.NA` → `None` conversion, `VARCHAR` length checks, and strict column ordering.
- **Checkpoint & Lease Governance (`load_control`):**
  - Enforces `UNIQUE (source_file, dataset)` and status `CHECK` constraints (including `PARTIAL`).
  - Tracks `worker_id`, `lock_token`, `lease_expires_at`, committed row counts, and batch checkpoints so interrupted runs resume cleanly without duplicating committed batches.
- **Current Migration Progress:**
  - **`Accessions`:** **876,075** committed rows (**39 / 56** files).
  - **`Separations`:** **501,517** committed rows (**24 / 56** files).
  - *Note:* Migration paused due to a network timeout (`SQLSTATE 08001 – Error 64` on `196.221.145.204:1433`); all committed checkpoints are preserved for immediate resumption.
- **Scope Distinction:** Current SQL work covers relational staging infrastructure and batch ingestion; SQL-layer Gold Star Schema / Stored Procedures are planned next steps while analytical modeling runs in Power BI.

---

## 8. BI Aggregation & Power Query

1. **Pre-Aggregation (`aggregate_employment.py`):**
   - Groups `Employment` (~123M rows) across 8 core dimensions (`agency`, `age_bracket`, `education_level_bracket`, `occupational_category`, `supervisory_status`, `work_schedule`, `veteran_indicator`, `duty_station_state`) and pre-calculates sums for `count`, `pay_total`, `pay_count`, and `los_total`.
   - Reduces table size by **~90%** to **~12M rows** (`employment_agg.parquet`) with 100% mathematical accuracy.
2. **Power Query Transformations:**
   - Loads `Employment` (aggregated), `Accessions` (23 core columns), and `Separations` (22 core columns; excludes `duty_station_state` as it is completely `NULL` in the source).
   - Generates a unified `period` date column (first day of each month) and enforces strict data types.

---

## 9. Star Schema Data Model

The Power BI semantic model follows a **Star Schema** with **26 One-to-Many (`1:*`)**, single-direction relationships. Fact tables never connect directly to each other; all cross-filtering flows through 9 shared dimension tables:

- **`DimDate`:** Full calendar table (`2022–2026`) marked as the official Date Table (`Year`, `Month No`, `Month` sorted by `Month No`, and `Year-Month` sorted by `YearMonthKey`).
- **8 Unified DAX Dimensions:** Built via `DISTINCT(FILTER(UNION(...), NOT ISBLANK(...)))` across the fact tables:
  - `DimAgency`, `DimAgeBracket`, `DimEducation`, `DimOccupationalCategory`, `DimSupervisoryStatus`, `DimWorkSchedule`, `DimVeteran`, and `DimState` *(linked to `Employment` and `Accessions` only)*.

---

## 10. DAX Measures & Calculated Columns

### Calculated Columns

- `Service Band` *(Separations)*: Groups `length_of_service_years` into 6 ordered tenure brackets (`1) Under 1` through `6) 20+`).
- `YearMonthKey` *(DimDate)*: Integer key (`YYYYMM`) for chronological axis sorting.

### Core DAX Measures

- **Workforce & Movement:**
  - `Headcount`: Point-in-time snapshot pulling the latest available month in the active filter context (`MAX(Employment[period])`) rather than summing across months.
  - `Avg Headcount`, `Headcount Prev Year`, `Headcount YoY %`
  - `Accessions`, `Separations`, `Net Change` (`[Accessions] - [Separations]`), `Hire to Separation Ratio`
- **Turnover & Special Exits:**
  - `Turnover %`, `Annualized Turnover %`, `Avg Monthly Separations`
  - `DRP Separations` & `DRP Share %`: Isolates exits linked to the Deferred Resignation Program (`drp_indicator = "Y"`).
- **Demographics & Compensation:**
  - `Pct 55+` (retirement eligibility risk), `Veteran %`, `Avg Service Years`
  - `Avg Pay`, `Avg Pay New Hires`, and `Pay Gap New Hires vs All`

---

## 11. Power BI Dashboard Structure

The Power BI report (`Power Bi/power.pbip`) opens with an interactive **Executive Workforce Intelligence Portal (`Home Page`)** linking via button navigation to **4 analytical report pages**:

1. **`Overview` (`Workforce & HR Overview Dashboard`):** Core KPIs (`Headcount`, `Accessions`, `Separations`, `Net Change`, `Turnover %`), `Headcount Trend`, `Turnover Rate Trend`, `Quarterly Net Change`, and `Accessions vs. Separations`.
2. **`Separations` (`Separations & Attrition Analysis`):** Exits by age group, tenure (`Service Band`), top 10 agencies, exit categories (`QUIT`, `RETIREMENT`, etc.), and `Monthly Separations & DRP Share %`.
3. **`Accessions` (`Accessions & Hiring Analysis`):** Top hiring agencies, appointment categories, age distribution, and monthly hiring timeline with `Hire to Separation Ratio`.
4. **`Employment` (`Workforce & Employment Demographics`):** Headcount distribution by age group, occupational category (`ADMINISTRATIVE`, `PROFESSIONAL`, etc.), supervisory status, and top 10 agencies.

---

## 12. Key Observations & Business Insights

### Technical & Data Engineering Takeaways

1. **Anonymized Snapshots Require No Deduplication:** Because there is no `employee_id`, identical rows represent distinct people sharing the same attributes; deduplicating would severely undercount headcount and movements.
2. **Expected vs. Redacted Nulls:** Large shares of `NULL` values stem from source redactions (`REDACTED` for DoD privacy/security) or non-applicable fields (such as blank duty states in `Separations`), rather than pipeline errors.
3. **Point-in-Time Snapshot Logic:** Summing monthly `Employment` rows across a year inflates headcount by 12x; using `MAX(Employment[period])` in DAX ensures accurate end-of-period headcount reporting.

### Key Workforce Findings (Jan 2022 – Aug 2026)

1. **Two Distinct Workforce Eras (Expansion Followed by Contraction):**
   - **2022 – Late 2024:** Steady growth from **2.15M** employees to a peak of **2.31M**.
   - **2025 – August 2026:** Sharp contraction bringing headcount down to **2.02M**, resulting in a cumulative net loss of **-73K** employees.
2. **September 2025 Exit Surge & DRP Impact:**
   - Exits spiked above **100K in a single month** (September 2025).
   - **80%** of September 2025 separations were driven by the **Deferred Resignation Program (`DRP`)**.
3. **2025 Hiring Freeze & Broken Seasonality:**
   - Historical summer hiring peaks (July–August in 2022–2024) broke down in **February–March 2025**, where hiring dropped below **5K/month** before beginning a gradual recovery in 2026.
4. **High Early-Tenure Attrition (`Under 1` Year):**
   - Outside of retirement-age staff (`20+` years of service), new hires with **less than 1 year of tenure (`Under 1`)** represent the second-largest separating group, signaling onboarding and early-retention challenges.
5. **Agency & Occupational Concentration:**
   - **Largest Agency:** The **Department of Veterans Affairs (VA)** leads all federal agencies with **~450K** employees.
   - **Dominant Roles & Hiring Demographics:** `ADMINISTRATIVE` (**37.8%**) and `PROFESSIONAL` (**28.74%**) roles account for two-thirds of the workforce, while new hiring heavily targets the **25–29** age bracket to offset retirement risk in the **55+** cohort.

---

## 13. Running Locally & Verification

### Local Setup

```powershell
git clone [https://github.com/nhahub/NHA-5-105.git](https://github.com/nhahub/NHA-5-105.git)
cd NHA-5-105
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run Incremental Fetch

```powershell
$env:YEAR_FROM = '2022'; $env:YEAR_TO = '2022'
$env:MONTH_FROM = '1';   $env:MONTH_TO = '3'
python scripts/ingestion/fetch_to_repo.py accessions
```

### Run Employment Pre-Aggregation for Power BI

```powershell
python scripts/analytics/aggregate_employment.py
```

### Run SQL Server Batch Loader

```powershell
python scripts/sql/data_loader.py
python scripts/sql/check_loading_leases.py
```

### Verify File Counts

```powershell
Get-ChildItem datasets -Recurse -Filter *.parquet |
  Group-Object { $_.Directory.Parent.Name + '/' + $_.Directory.Name } |
  Select-Object Name, Count
```

*Expected output:* **12 files** per dataset for `2022–2025` and **8 files** per dataset for `2026`.

---

## 14. Design Decisions

| Decision                                  | Rationale                                                                                        |
| :---------------------------------------- | :----------------------------------------------------------------------------------------------- |
| **Parquet over CSV**                | Preserves schema/data types, compresses heavily, and supports columnar reads in DuckDB/Power BI. |
| **Retaining Duplicate Rows**        | No `employee_id` exists; identical rows represent distinct people sharing attributes.          |
| **Checkpoint & Lease SQL Loader**   | Enables safe 5,000-row batch ingestion with automatic recovery after network interruptions.      |
| **Pre-Aggregating `Employment`**  | Cuts row count by ~90% (123M → 12M) for fast Power BI imports without losing metric accuracy.   |
| **Point-in-Time `Headcount` DAX** | Prevents inflated sums when viewing multi-month or annual timeframes.                            |

---

## 15. Troubleshooting & Security

- **Troubleshooting:**
  - `SQLSTATE 08001 – Error 64`: Indicates a remote SQL Server connection drop; re-running `data_loader.py` resumes automatically from the last committed batch in `load_control`.
  - `HTTP 408 / Push Rejected`: Never commit large `datasets/` files from a local machine; use GitHub Actions for dataset commits and exclude `datasets/` when pushing local code/BI updates.
  - `ArrowMemoryError`: Ensure `aggregate_employment.py` runs month-by-month rather than loading all 56 `Employment` files into RAM simultaneously.
- **Security:**
  - No API keys, database passwords, or connection strings are committed to the repository. `.env` and `profiles.yml` are excluded via `.gitignore`.

---

## 16. Limitations & Next Steps

- **Partial 2026 Coverage:** Data runs through **August 2026**; full-year comparisons against 2022–2025 must account for the 8-month window.
- **Source Redactions:** Fields marked `REDACTED` by OPM (notably DoD duty stations/pay and `Separations` states) remain `NULL` and cannot be recovered.
- **No Longitudinal Person Tracking:** Because records are anonymized monthly snapshots/events, individual employee career paths cannot be tracked across months.
- **Planned Enhancements:**
  - Resume SQL Server batch migration once remote connectivity is restored and build Gold-layer Views / Stored Procedures on top of `hana_opm`.
  - Add a monthly `schedule:` cron trigger to `.github/workflows/fetch-to-repo.yml` for hands-free OPM updates.

---

## License

See [LICENSE](LICENSE).
