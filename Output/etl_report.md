# ETL Data Quality & Schema Report
_Generated: 2026-05-16 15:46:22_

---

## `dim_product`
- **Rows:** 2,495
- **Columns:** 6

| Column | dtype | Nulls | Unique |
|--------|-------|-------|--------|
| `product_key` | int64 | 0 | 2495 |
| `product_name` | object | 0 | 2495 |
| `brand` | object | 0 | 11 |
| `product_line` | object | 0 | 32 |
| `subcategory` | object | 0 | 32 |
| `category` | object | 0 | 8 |

**Sample (first 3 rows):**

```
 product_key                        product_name   brand product_line subcategory category
           1 Contoso 512MB MP3 Player E51 Silver Contoso      MP4&MP3     MP4&MP3    Audio
           2   Contoso 512MB MP3 Player E51 Blue Contoso      MP4&MP3     MP4&MP3    Audio
           3    Contoso 1G MP3 Player E100 White Contoso      MP4&MP3     MP4&MP3    Audio
```

## `dim_customer`
- **Rows:** 8,868
- **Columns:** 5

| Column | dtype | Nulls | Unique |
|--------|-------|-------|--------|
| `customer_key` | int64 | 0 | 8868 |
| `customer_code` | object | 0 | 8868 |
| `name` | object | 0 | 8585 |
| `education` | object | 0 | 6 |
| `occupation` | object | 0 | 6 |

**Sample (first 3 rows):**

```
 customer_key customer_code            name education occupation
           13         11012  Walker, Lauren Bachelors Management
           14         11013    Jenkins, Ian Bachelors Management
           15         11014 Bennett, Sydney Bachelors Management
```

## `dim_geography`
- **Rows:** 306
- **Columns:** 5

| Column | dtype | Nulls | Unique |
|--------|-------|-------|--------|
| `geography_id` | int64 | 0 | 306 |
| `continent` | object | 0 | 3 |
| `country_region` | object | 0 | 3 |
| `state` | object | 0 | 41 |
| `city` | object | 0 | 305 |

**Sample (first 3 rows):**

```
 geography_id     continent country_region      state       city
            1 North America  United States Washington    Spokane
            2 North America  United States California Bellflower
            3 North America  United States     Oregon  Beaverton
```

## `fact_sales`
- **Rows:** 298,246
- **Columns:** 11

| Column | dtype | Nulls | Unique |
|--------|-------|-------|--------|
| `sale_id` | int64 | 0 | 298246 |
| `date_key` | int32 | 0 | 603 |
| `product_key` | int64 | 0 | 2495 |
| `customer_key` | int64 | 0 | 8868 |
| `geography_id` | int64 | 0 | 306 |
| `year` | int64 | 0 | 2 |
| `month` | int64 | 0 | 12 |
| `order_date` | datetime64[ns] | 0 | 603 |
| `quantity` | Int64 | 0 | 4 |
| `net_price` | float64 | 0 | 1960 |
| `total_sales` | Float64 | 0 | 6444 |

**Sample (first 3 rows):**

```
 sale_id  date_key  product_key  customer_key  geography_id  year  month order_date  quantity  net_price  total_sales
       1  20080101         2492         18813             1  2008      1 2008-01-01         1    23.7405        23.74
       2  20080101         2492         18813             1  2008      1 2008-01-01         1    23.7405        23.74
       3  20080101         2492         18813             1  2008      1 2008-01-01         1    23.7405        23.74
```

## `fact_forecast`
- **Rows:** 33
- **Columns:** 5

| Column | dtype | Nulls | Unique |
|--------|-------|-------|--------|
| `forecast_id` | int64 | 0 | 33 |
| `country_region` | object | 0 | 3 |
| `brand` | object | 0 | 11 |
| `forecast_amount` | int64 | 0 | 33 |
| `year` | Int64 | 0 | 1 |

**Sample (first 3 rows):**

```
 forecast_id country_region           brand  forecast_amount  year
           1          China        A. Datum           201487  2009
           2          China Adventure Works           399490  2009
           3          China         Contoso          1173308  2009
```

## `dim_date`
- **Rows:** 731
- **Columns:** 15

| Column | dtype | Nulls | Unique |
|--------|-------|-------|--------|
| `date_key` | int64 | 0 | 731 |
| `full_date` | object | 0 | 731 |
| `year` | int64 | 0 | 2 |
| `quarter` | int64 | 0 | 4 |
| `quarter_label` | object | 0 | 4 |
| `month` | int64 | 0 | 12 |
| `month_name` | object | 0 | 12 |
| `month_short` | object | 0 | 12 |
| `week_of_year` | int32 | 0 | 53 |
| `day_of_month` | int64 | 0 | 31 |
| `day_of_week` | int64 | 0 | 7 |
| `day_name` | object | 0 | 7 |
| `is_weekend` | bool | 0 | 2 |
| `year_month` | object | 0 | 24 |
| `year_quarter` | object | 0 | 8 |

**Sample (first 3 rows):**

```
 date_key  full_date  year  quarter quarter_label  month month_name month_short  week_of_year  day_of_month  day_of_week  day_name  is_weekend year_month year_quarter
 20080101 2008-01-01  2008        1            Q1      1    January         Jan             1             1            2   Tuesday       False    2008-01      2008-Q1
 20080102 2008-01-02  2008        1            Q1      1    January         Jan             1             2            3 Wednesday       False    2008-01      2008-Q1
 20080103 2008-01-03  2008        1            Q1      1    January         Jan             1             3            4  Thursday       False    2008-01      2008-Q1
```
