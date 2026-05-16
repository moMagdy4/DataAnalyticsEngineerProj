from imports import *
from log import *

# =============================================================================
# EXTRACT PHASE
# =============================================================================


def extract(path: str, label: str) -> pd.DataFrame:
    """Load a JSON file and return a raw DataFrame."""
    log.info(f"[EXTRACT] Loading {label} → {path}")
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    df = pd.DataFrame(raw)
    log.info(f"[EXTRACT] {label}: {len(df):,} rows × {len(df.columns)} cols")
    log.info(f"[EXTRACT] Columns: {list(df.columns)}")
    return df


'''
For Exploring and Auditing

'''


def audit(df: pd.DataFrame, label: str) -> None:
    """Log data-quality summary."""
    log.info(f"\n{'='*60}")
    log.info(f"[AUDIT] {label}")
    log.info(f"  Shape           : {df.shape}")

    nulls = df.isnull().sum()
    null_pct = (nulls / len(df) * 100).round(1)
    null_report = pd.DataFrame({"null_count": nulls, "null_%": null_pct})
    null_report = null_report[null_report["null_count"] > 0]
    if not null_report.empty:
        log.info(f"  Null fields:\n{null_report.to_string()}")
    else:
        log.info("  No nulls found.")

    dups = df.duplicated().sum()
    log.info(f"  Duplicate rows  : {dups:,}")

    for col in df.columns:
        n_unique = df[col].nunique()
        log.info(
            f"  {col:<30} dtype={str(df[col].dtype):<10} unique={n_unique:,}")
    log.info(f"{'='*60}\n")


# =============================================================================
# TRANSFORM PHASE
# =============================================================================


'''
Transform Sales data
'''


def transform_sales(df: pd.DataFrame) -> dict:
    """
    Clean & normalise the flat sales JSON into 4 dimension tables
    and 1 fact table.

    Issues found & handled
    ──────────────────────
    • 'Name', 'Education', 'Occupation'     → all-null; flagged as Unknown
    • 'Color' field contains subcategory    → renamed, actual colour unknown
    • Duplicate rows                        → investigated; kept (same order can
                                              appear many times for large orders)
    • 'OrderDate' stored as string M/D/YYYY → parsed to date
    • 'Net Price' is unit price             → TotalSales = Quantity × NetPrice
    • No surrogate keys on input            → generated from natural keys
    """

    log.info("[TRANSFORM] Sales — starting …")
    df = df.copy()

    # Standardise column names
    df.columns = (
        df.columns
        .str.strip()
        .str.replace(" ", "_")
        .str.lower()
    )

    # Trim whitespace from strings
    str_cols = df.select_dtypes(include="object").columns
    for c in str_cols:
        df[c] = df[c].astype(str).str.strip()
        # restore NaN from str cast
        df[c] = df[c].replace("nan", np.nan)

    # Parse data
    log.info("[TRANSFORM] Parsing OrderDate …")
    df["order_date"] = pd.to_datetime(
        df["orderdate"], format="%m/%d/%Y", errors="coerce")
    invalid_dates = df["order_date"].isnull().sum()
    if invalid_dates:
        log.warning(f"  {invalid_dates} rows with unparseable dates → dropped")
        df = df[df["order_date"].notna()].copy()

    df["year"] = df["order_date"].dt.year
    df["month"] = df["order_date"].dt.month

    # Date key as integer YYYYMMDD for Power BI relationships
    df["date_key"] = df["order_date"].dt.strftime("%Y%m%d").astype(int)

    # Calculate metrics
    df["net_price"] = pd.to_numeric(df["net_price"], errors="coerce").round(4)
    df["quantity"] = pd.to_numeric(
        df["quantity"],  errors="coerce").astype("Int64")
    df["total_sales"] = (df["quantity"] * df["net_price"]).round(2)

    for col in ["name", "education", "occupation"]:
        if col in df.columns:
            df[col] = df[col].replace("None", np.nan)
            df[col] = df[col].fillna("Anonymous")

    # In the source, 'Color' contains subcategory text, NOT actual colour.
    # We rename it to avoid confusion; it will land in dim_product.
    # original mislabelled field
    df = df.rename(columns={"color": "product_line"})

    # ProductKey & CustomerKey are already integers — use as-is.
    # Geography key: composite of Country + State + City
    df["geography_key"] = (
        df["countryregion"].fillna("") + "|" +
        df["state"].fillna("") + "|" +
        df["city"].fillna("")
    )
    geo_map = {v: i + 1 for i, v in enumerate(df["geography_key"].unique())}
    df["geography_id"] = df["geography_key"].map(geo_map)

    # dim_product
    dim_product = (
        df[["productkey", "product_name", "brand",
            "product_line", "subcategory", "category"]]
        .drop_duplicates(subset=["productkey"])
        .rename(columns={
            "productkey": "product_key",
            "product_name": "product_name",
        })
        .sort_values("product_key")
        .reset_index(drop=True)
    )
    log.info(f"[TRANSFORM] dim_product: {len(dim_product):,} rows")

    # dim_customer
    dim_customer = (
        df[["customerkey", "customer_code", "name", "education", "occupation"]]
        .drop_duplicates(subset=["customerkey"])
        .rename(columns={"customerkey": "customer_key"})
        .sort_values("customer_key")
        .reset_index(drop=True)
    )
    log.info(f"[TRANSFORM] dim_customer: {len(dim_customer):,} rows")

    # dim_geography
    dim_geography = (
        df[["geography_id", "continent", "countryregion", "state", "city"]]
        .drop_duplicates(subset=["geography_id"])
        .rename(columns={"countryregion": "country_region"})
        .sort_values("geography_id")
        .reset_index(drop=True)
    )
    log.info(f"[TRANSFORM] dim_geography: {len(dim_geography):,} rows")

    # Build FACT table
    fact_sales = (
        df[[
            "date_key", "productkey", "customerkey", "geography_id",
            "year", "month", "order_date",
            "quantity", "net_price", "total_sales",
        ]]
        .rename(columns={
            "productkey": "product_key",
            "customerkey": "customer_key",
        })
        .reset_index(drop=True)
    )
    # Add a surrogate row ID
    fact_sales.insert(0, "sale_id", range(1, len(fact_sales) + 1))
    log.info(f"[TRANSFORM] fact_sales: {len(fact_sales):,} rows")

    return {
        "dim_product": dim_product,
        "dim_customer": dim_customer,
        "dim_geography": dim_geography,
        "fact_sales": fact_sales,
    }


'''
Transform forecast data
'''


def transform_forecast(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean the forecast JSON.

    Granularity: Year × CountryRegion × Brand  (no product-level detail)
    This is COARSER than fact_sales, which is at row/transaction level.
    The Power BI model will handle the granularity mismatch via relationships
    at the Year + CountryRegion + Brand grain.
    """
    log.info("[TRANSFORM] Forecast — starting …")
    df = df.copy()

    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    # Rename
    df = df.rename(columns={
        "countryregion": "country_region",
        "forecast": "forecast_amount",
        "year": "year",
        "brand": "brand",
    })

    # Types
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["forecast_amount"] = pd.to_numeric(
        df["forecast_amount"], errors="coerce").round(2)

    # String clean
    for c in ["country_region", "brand"]:
        df[c] = df[c].astype(str).str.strip()

    # Validate
    null_check = df.isnull().sum()
    if null_check.any():
        log.warning(
            f"[TRANSFORM] Forecast nulls:\n{null_check[null_check > 0]}")

    # Surrogate key
    df.insert(0, "forecast_id", range(1, len(df) + 1))

    log.info(f"[TRANSFORM] fact_forecast: {len(df):,} rows")
    return df


'''
For Dim date
'''


def build_dim_date(min_year: int = 2008, max_year: int = 2009) -> pd.DataFrame:
    """
    Generate a complete date dimension spanning min_year … max_year.
    date_key (YYYYMMDD int) is the PK that links to fact_sales.
    """
    log.info(f"[TRANSFORM] dim_date: generating {min_year}–{max_year} …")
    dates = pd.date_range(
        start=f"{min_year}-01-01",
        end=f"{max_year}-12-31",
        freq="D",
    )
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "full_date": dates.date,
        "year": dates.year,
        "quarter": dates.quarter,
        "quarter_label": "Q" + dates.quarter.astype(str),
        "month": dates.month,
        "month_name": dates.month_name(),
        "month_short": dates.strftime("%b"),
        "week_of_year": dates.isocalendar().week.astype(int),
        "day_of_month": dates.day,
        "day_of_week": dates.dayofweek + 1,   # 1=Mon … 7=Sun
        "day_name": dates.day_name(),
        "is_weekend": dates.dayofweek >= 5,
        "year_month": dates.strftime("%Y-%m"),
        "year_quarter": dates.year.astype(str) + "-Q" + dates.quarter.astype(str),
    })
    log.info(f"[TRANSFORM] dim_date: {len(dim_date):,} rows")
    return dim_date


# =============================================================================
# LOAD PHASE
# =============================================================================
def load(tables: dict, output_dir: str) -> None:
    """Write each DataFrame to a CSV file."""
    log.info("[LOAD] Writing CSV outputs …")
    for name, df in tables.items():
        path = os.path.join(output_dir, f"{name}.csv")
        # utf-8-sig for Excel compat
        df.to_csv(path, index=False, encoding="utf-8-sig")
        log.info(f"  ✓  {name:<20} → {path}  ({len(df):,} rows)")


# =============================================================================
# GENERATE MARKDOWN FILE FOR DOCUMENTATION
# =============================================================================
def generate_report(tables: dict, output_dir: str) -> None:
    """Write a markdown data-quality & schema report."""
    lines = [
        "# ETL Data Quality & Schema Report",
        f"_Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n",
        "---\n",
    ]

    for name, df in tables.items():
        lines.append(f"## `{name}`")
        lines.append(f"- **Rows:** {len(df):,}")
        lines.append(f"- **Columns:** {len(df.columns)}\n")

        # Schema
        lines.append("| Column | dtype | Nulls | Unique |")
        lines.append("|--------|-------|-------|--------|")
        for col in df.columns:
            dtype = str(df[col].dtype)
            nulls = int(df[col].isnull().sum())
            unique = int(df[col].nunique())
            lines.append(f"| `{col}` | {dtype} | {nulls} | {unique} |")

        # Sample
        lines.append("\n**Sample (first 3 rows):**\n")
        lines.append("```")
        lines.append(df.head(3).to_string(index=False))
        lines.append("```\n")

    report_path = os.path.join(output_dir, "etl_report.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log.info(f"[REPORT] Written → {report_path}")
