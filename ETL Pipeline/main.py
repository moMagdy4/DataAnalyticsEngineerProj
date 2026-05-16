from imports import *
from utils import *
from config import *


def main():
    log.info("=" * 60)
    log.info("  ETL PIPELINE START")
    log.info("=" * 60)

    # Extract
    raw_sales = extract(INPUT_SALES,    "Sales")
    raw_forecast = extract(INPUT_FORECAST, "Forecast")

    # Audit
    audit(raw_sales,    "Sales (raw)")
    audit(raw_forecast, "Forecast (raw)")

    # Transform
    sales_tables = transform_sales(raw_sales)
    fact_forecast = transform_forecast(raw_forecast)

    # Date dimension
    # Cover both years present in data + forecast
    all_years = sorted(sales_tables["fact_sales"]
                       ["year"].dropna().unique().tolist())
    min_year, max_year = int(min(all_years)), int(max(all_years))
    # Also include forecast years
    fc_years = fact_forecast["year"].dropna().unique().tolist()
    min_year = min(min_year, int(min(fc_years)))
    max_year = max(max_year, int(max(fc_years)))
    dim_date = build_dim_date(min_year, max_year)

    # Collect all tables
    all_tables = {
        **sales_tables,
        "fact_forecast": fact_forecast,
        "dim_date": dim_date,
    }

    # Load
    load(all_tables, OUTPUT_DIR)

    # Report
    generate_report(all_tables, OUTPUT_DIR)

    log.info("=" * 60)
    log.info("  ETL PIPELINE COMPLETE  ✓")
    log.info("=" * 60)

    # Print summary
    print("Output files:")
    for name in all_tables:
        path = os.path.join(OUTPUT_DIR, f"{name}.csv")
        size = os.path.getsize(path) / 1024
        print(f"   {name:<22}  {size:>8.1f} KB")

    print("Table summary:")
    for name, df in all_tables.items():
        print(f"   {name:<22}  {len(df):>8,} rows  ×  {len(df.columns)} cols")


if __name__ == "__main__":
    main()
