# Sales Analytics Dashboard — Project Documentation

**Project:** Tech Products Sales Analytics  
**Tools:** Python 3 · pandas · Power BI Desktop  


---

## Table of contents

1. [Project overview](#1-project-overview)
2. [Repository structure](#2-repository-structure)
3. [ETL pipeline logic](#3-etl-pipeline-logic)
4. [Data model](#4-data-model)
5. [DAX measures](#5-dax-measures)
6. [Dashboard design](#6-dashboard-design)
7. [Key assumptions](#7-key-assumptions)
8. [Known limitations](#8-known-limitations)

---

## 1. Project overview

The sales department required an end-to-end analytics solution to help the sales team make decisions based on product trends and customer behaviour. The deliverable is a single-page Power BI dashboard backed by a clean star-schema data model, fed by a Python ETL pipeline that transforms raw JSON exports into structured CSV tables.

The solution covers six analytical requirements:

| # | Requirement |
|---|---|
| 1 | Total sales in dollars across multiple time granularities |
| 2 | Year-over-year comparison between 2008 and 2009 |
| 3 | Top 10 products and their share of total sales |
| 4 | Forecast 2009 vs actual sales |
| 5 | Top customer behaviour and product purchasing patterns |
| 6 | All of the above filterable by country and state |

---

## 2. Repository structure

```
+---data
|       forecast.json
|       Sales.json
|
+---Data Model
|       Data Model.JPG
|
+---ETL Pipeline
|   |   config.py
|   |   imports.py
|   |   log.py
|   |   main.py
|   |   utils.py
|   |
|   \---__pycache__
|           config.cpython-311.pyc
|           imports.cpython-311.pyc
|           log.cpython-311.pyc
|           utils.cpython-311.pyc
|
+---Output
|       dim_customer.csv
|       dim_date.csv
|       dim_geography.csv
|       dim_product.csv
|       fact_forecast.csv
|       fact_sales.csv
|
\---PowerBI
        Sales.pbix
        Sales.pdf

```

---

## 3. ETL pipeline logic

The pipeline (`ETL pipeline`) follows a standard Extract → Audit → Transform → Load flow.

### 3.1 Source files

| File | Format | Rows (full dataset) | Description |
|---|---|---|---|
| `Sales.json` | JSON array | ~180 MB | Transactional sales records |
| `forecast.json` | JSON array | 33 | Annual forecast by brand and country |

### 3.2 Extract

Both files are loaded with Python's built-in `json` module into pandas DataFrames. Column names, row counts, and data types are logged immediately for traceability.

### 3.3 Audit

Before any transformation, the pipeline runs a data quality audit on both raw DataFrames and logs:

- Null counts and null percentage per column
- Duplicate row counts
- Unique value counts per column
- Inferred data types

This produces a visible record of every quality issue found before it is resolved, rather than silently fixing issues.

### 3.4 Transform — Sales

The flat sales JSON is normalised into four output tables through the following steps:

**Step 1 — Column standardisation**  
Column names are stripped of whitespace, lowercased, and spaces replaced with underscores for SQL compatibility.

**Step 2 — String cleaning**  
All string columns are cast through `.astype(str).str.strip()`. The replace map `{"nan": np.nan, "None": np.nan, "": np.nan}` restores genuine nulls that Python's string cast converts to literal text — this was a critical fix to ensure null detection downstream works correctly.

**Step 3 — Date parsing**  
`OrderDate` is stored in the source as `"M/D/YYYY"` string format. It is parsed to a proper `datetime` type using `pd.to_datetime(format="%m/%d/%Y")`. Unparseable rows are dropped and counted in the log. A `date_key` integer column (`YYYYMMDD`) is derived for use as a fast join key in Power BI.

**Step 4 — Derived metrics**  
`total_sales` is calculated as `quantity × net_price` and rounded to 2 decimal places. This avoids relying on the source to pre-aggregate, and ensures the metric is reproducible from its components.

**Step 5 — The `color` field renaming**  
The source column named `Color` does not contain colour values — it contains subcategory text. It is renamed to `product_line` to prevent misuse in Power BI visuals.

**Step 6 — Customer demographic null handling**  
The fields `Name`, `Education`, and `Occupation` are null for a subset of customers (anonymous or guest purchasers with no CRM profile). Rather than a blanket `fillna("Unknown")`, the pipeline:

1. Captures `has_demographics = name.notna()` while nulls are still raw
2. Fills `name` with `"Anonymous"` and `education` / `occupation` with `"Not provided"`

This preserves the distinction between customers with complete profiles and anonymous ones, enabling Power BI visuals to filter demographic breakdowns without excluding anonymous customers from revenue totals.

**Step 7 — Geography surrogate key**  
No geography primary key exists in the source. A composite key is built from `Country + State + City`, mapped to an integer `geography_id` surrogate. This enables a proper 1:many relationship from `dim_geography` to `fact_sales`.

**Step 8 — Dimension extraction**  
Four dimension tables are extracted by deduplicating on their natural keys:

| Table | Dedup key | Columns |
|---|---|---|
| `dim_product` | `product_key` | product_key, product_name, brand, product_line, subcategory, category |
| `dim_customer` | `customer_key` | customer_key, customer_code, name, education, occupation, has_demographics |
| `dim_geography` | `geography_id` | geography_id, continent, country_region, state, city |
| `dim_date` | generated | 15 calendar attributes, 731 rows covering 2008–2009 |

**Step 9 — Fact table construction**  
`fact_sales` retains the foreign keys (`date_key`, `product_key`, `customer_key`, `geography_id`) and the metrics (`quantity`, `net_price`, `total_sales`). A surrogate `sale_id` row identifier is prepended.

### 3.5 Transform — Forecast

The forecast JSON requires minimal transformation:

- Column names standardised
- `year` cast to integer, `forecast_amount` cast to float
- String fields trimmed
- Surrogate `forecast_id` prepended

No null values were found in the forecast data.

### 3.6 Load

All six tables are written to CSV using `utf-8-sig` encoding (BOM included) for direct compatibility with Excel and Power BI's CSV import without character encoding errors.

---

## 4. Data model

### 4.1 Schema

The model is a **star schema** with two fact tables sharing four dimension tables.

```
                        dim_date
                       (731 rows)
                      PK: date_key
                           │
              ┌────────────┴────────────┐
              │ date_key (1:many)       │ year (many:many)
              ▼                         ▼
         fact_sales               fact_forecast
         (row grain)              (year/brand grain)
              │                         │
    ┌─────────┼──────────┐              ├── brand (many:many) ──► dim_product
    │         │          │              │
    ▼         ▼          ▼
dim_product  dim_customer  dim_geography
(product_key) (customer_key) (geography_id)
```

### 4.2 Relationships

**fact_sales — standard 1:many integer key joins**

| Dimension | Key | Cardinality | Filter direction |
|---|---|---|---|
| dim_date | date_key | 1 : many | Single |
| dim_product | product_key | 1 : many | Single |
| dim_customer | customer_key | 1 : many | Single |
| dim_geography | geography_id | 1 : many | Single |

**fact_forecast — grain-bridged many:many joins**

| Dimension | Key | Cardinality | Filter direction |
|---|---|---|---|
| dim_date | year | many : many | Single |
| dim_product | brand | many : many | Single |

The `dim_geography → fact_forecast` relationship was intentionally removed during development. Connecting `dim_geography[country_region]` to `fact_forecast[country_region]` created an ambiguous filter path because `dim_geography` already connects to `fact_sales`, producing two competing paths between the same dimension and the forecast fact. Power BI raised a circular dependency warning. The relationship was dropped and forecast figures are not filterable by country or state — which is also consistent with the forecast data's own coarser grain.

### 4.3 Granularity mismatch

The two fact tables operate at fundamentally different grains:

- `fact_sales` → one row per transaction (day + product + customer + geography)
- `fact_forecast` → one row per year + brand + country combination

This is why `fact_forecast` uses many:many relationships. `dim_date` has one row per day — 365 rows all share the same `year` value of 2009. Neither side of the year join is unique, so the cardinality must be many:many. The same logic applies to `brand`.

Cross-filter direction is Single on every relationship in the model to prevent circular filter propagation and to enforce the principle that dimensions filter facts, never the reverse.

### 4.4 dim_date

`dim_date` is marked as the official date table in Power BI using the `full_date` column (Date type, gap-free from 2008-01-01 to 2009-12-31). This enables all time-intelligence DAX functions including `SAMEPERIODLASTYEAR`, `TOTALYTD`, and `DATESBETWEEN`. The `date_key` integer column (YYYYMMDD format) serves as the physical join key to `fact_sales`.

---

## 5. DAX measures

All measures are stored in a fact_sales and fact_forecast.
> This is some of the measuers that I use
>
>You can find the others in pbix file

### 5.1 Core sales measures

```dax
Total Sales = SUM(fact_sales[total_sales])

Sales YTD = TOTALYTD([Total Sales], dim_date[full_date])

Sales PY = CALCULATE([Total Sales], SAMEPERIODLASTYEAR(dim_date[full_date]))

YoY Growth $ = [Total Sales] - [Sales PY]

YoY Growth % = DIVIDE([YoY Growth $], [Sales PY], BLANK())
```

### 5.2 Forecast measures

```dax
Forecast 2009 =
CALCULATE(
    SUM(fact_forecast[forecast_amount]),
    FILTER(ALL(fact_forecast), fact_forecast[year] = 2009)
)

Forecast Gap $ = [Sales 2009] - [Forecast 2009]

Forecast Gap % = DIVIDE([Forecast Gap $], [Forecast 2009], BLANK())
```

`FILTER(ALL(fact_forecast), ...)` is used instead of a simple context filter to isolate the forecast calculation from unintended filter propagation through the many:many relationships.

---

## 7. Key assumptions

**A1 — total_sales is quantity × net_price**  
The source does not provide a pre-calculated line total. `total_sales` is derived as `quantity × net_price` in the ETL. This assumes `net_price` is the unit price after any discounts already applied, not the list price.

**A2 — Anonymous customers are real customers**  
The 256 customers (out of 8,868) with null Name, Education, and Occupation are treated as legitimate anonymous purchasers — not data errors. Their transactions are included in all revenue totals. They are excluded from demographic breakdowns using the `has_demographics` flag.

**A3 — The `Color` source field contains subcategory text**  
The field named `Color` in the source JSON does not contain colour values. It was renamed to `product_line` in the ETL to reflect its actual content. No actual product colour data is available.


**A4 — Geography relationship removed from fact_forecast**  
The `dim_geography → fact_forecast` relationship was removed to resolve an ambiguous filter path. Forecast figures cannot be sliced by country or state. This is a modelling decision, not a data limitation — the forecast data does contain a `country_region` column, but connecting it created circular dependency errors in Power BI.

