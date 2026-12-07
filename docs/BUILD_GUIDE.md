# Power BI build guide – Group 2 HDB report (Sprint 3)

**Issues:** #14 Data model · #15 DAX measures · #16 Pages, slicers, drill-through (Zaki) · #17 Validate against Python (Budi)
**Files in this kit:** `bg_*.png` page backgrounds · `HDB_dark_theme.json` · `measures.dax` · `PLACEMENT_GUIDE.txt` (exact X / Y / W / H for every visual)
**Save as:** `reports/group2_hdb_dashboard.pbix`

---

## 1. Load the data (Power Query) 

**Get data → Text/CSV**, load four files from `data/clean/`, then **Transform data**:

| Query name      | File                         | Set these types                                                                                                                                                                                                                                                                                   |
| --------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Sales`       | `hdb_resale_clean.csv`     | `month_date` Date · `resale_price`, `price_per_sqm`, `floor_area_sqm`, `remaining_lease_years`, `storey_low/high/mid`, `flat_age_years`, `rpi_index` Decimal · `_id`, `year`, `lease_commence_date` Whole number · `flag_*`, `lease_imputed` True/False · rest Text |
| `TownMonthly` | `town_monthly_metrics.csv` | `month_date` Date · numbers Decimal · `transactions` Whole                                                                                                                                                                                                                                  |
| `TownGrowth`  | `town_growth_rank.csv`     | numbers Decimal · `rank` Whole                                                                                                                                                                                                                                                                 |
| `Quarter`     | `quarterly_benchmark.csv`  | `quarter` Text · numbers Decimal · `transactions` Whole                                                                                                                                                                                                                                     |

- `month_date` is ISO `YYYY-MM-DD`, so it reads as a date with no locale changes.
- **Close & Apply**. Check row counts in the Data view: `Sales` should equal the clean rows in `02_clean`'s cleaning log.

## 2. Model (star schema) 

Create the calculated tables `Date` and `Town` and the two sort columns from `measures.dax`. Mark `Date` as date table. Then in **Model view** create these relationships (all **one-to-many, single direction**):

| From (one)           | To (many)                   |
| -------------------- | --------------------------- |
| `Date[Date]`       | `Sales[month_date]`       |
| `Date[Date]`       | `TownMonthly[month_date]` |
| `Town[town]`       | `Sales[town]`             |
| `Town[town]`       | `TownMonthly[town]`       |
| `Town[town]`       | `TownGrowth[town]`        |
| `Quarter[quarter]` | `Sales[quarter]`          |

**Why a separate `Quarter` table:** `Sales[rpi_index]` repeats the same index on every transaction in a quarter, so summing it would multiply it by thousands. The index is read **only** from `Quarter` (one row per quarter) with `AVERAGE`.

**Hide** (right-click → Hide in report view) so nobody drags the wrong field: `Sales[rpi_index]`, `Sales[town]`, `Sales[month_date]`, `Sales[quarter]`, `TownMonthly[town]`, `TownMonthly[month_date]`, `TownGrowth[town]`. Use `Town[town]`, `Date[...]` and `Quarter[quarter]` in visuals.

**Report-level filters** (Filters pane → *Filters on all pages*): `Sales[flag_price]` = False and `Sales[flag_area]` = False – the same rows `03_analysis` analyses.

## 3. Measures 

**Home → Enter data** → name the table `_Measures` → Load. Add each measure from `measures.dax` to it. Formats:

| Format                            | Measures                                                                          |
| --------------------------------- | --------------------------------------------------------------------------------- |
| Whole number, thousands separator | Transactions                                                                      |
| Currency S$, 0 decimals           | Median Price, Median PSM, Median PSM *, Rolling 12M Median PSM                    |
| Percentage, 1 decimal             | YoY PSM %, YoY Latest 12M %, Growth %, Floor Premium %, Very High Floor Premium % |
| Decimal, 1 decimal                | Avg Remaining Lease, Our Index, RPI Rebased, Gap Pts, *Latest                     |

## 4. Look and feel 

1. **View → Themes → Browse for themes** → `HDB_dark_theme.json`.
2. Each page: **Format page → Canvas background → Image** → that page's PNG, **Image fit: Fit**, **Transparency 0%**. **Wallpaper** `#0A1020`.
3. Place every visual with the numbers in `PLACEMENT_GUIDE.txt` (Format → General → Properties → Size and position). Visual titles ON.
4. **Navigation:** 6 blank buttons on the left rail (X 12, W 44, H 44, Y = 96 / 156 / 216 / 276 / 336 / 396), each with an icon and **Action → Page navigation** to its page. The highlighted slot in each background already marks the current page.
5. **Slicer strip** (every page, `Y 84`): Year (between slider, `Date[Year]`), Town (dropdown), Flat type (tiles), Lease band (dropdown). **View → Sync slicers** across pages. Add a **Reset** button (bookmark of the unfiltered state) at the right end of the strip.

## 5. Pages

| Page                                    | Answers                         | Visuals (positions in PLACEMENT_GUIDE.txt)                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| --------------------------------------- | ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **1 Overview**                    | Context                         | Cards: Transactions · Median Price · Median PSM · YoY Latest 12M % · Avg Remaining Lease. Line: `Date[Month]` × Median PSM + Rolling 12M Median PSM. Bar: `Sales[flat_type]` × Median PSM. Column: `Date[Year]` × Transactions. Bar: Top 10 `Town[town]` by Median PSM (Filters → Top N). **Optional field parameter:** Modeling → New parameter → Fields (Median Price, Median PSM, Transactions) → one line chart that switches metric.                                           |
| **2 Towns · Q1**                 | Fastest-growing towns           | Bar: `Town[town]` × Growth %, sorted descending, title = `[Title Town Growth]` (fx), conditional colour: rule on Town Growth Rank ≤ 3 → accent. Matrix: rows `Town[town]`, columns `Date[Year]`, values Median PSM, **background colour scale**. Line: `Date[Month]` × Rolling 12M Median PSM, legend `Town[town]` (filter to 3–5 towns). **Tooltip:** bar chart → Format → General → Tooltips → Report page → *Town tooltip*.                                           |
| **3 Lease & floors · Q2 Q3**     | Lease effect, floor premium     | Cards: Median PSM Lease 90+ · Median PSM Lease <60 · Very High Floor Premium %. Column: `Sales[lease_band]` × Median PSM. Scatter: Details `Town[town]`, X Avg Remaining Lease, Y Median PSM, size Transactions. Column: `Sales[storey_band]` × Floor Premium %. Matrix: rows lease_band, columns storey_band, Median PSM with colour scale. **Note:** like `03_analysis`, compare like-for-like by setting Flat type = 4 ROOM and the last 2 years in the slicers.                        |
| **4 Flat types · Q4**            | Which types / models hold value | Bar: `Sales[flat_type]` × Growth %. Bar: `Sales[flat_model]` × Growth %, Top N 10 by Growth % with a visual filter Transactions ≥ 100. Line with **small multiples** = `Sales[flat_type]`: `Date[Year]` × Median PSM.                                                                                                                                                                                                                                                                      |
| **5 Benchmark · Q5**             | Our data vs HDB's index         | Cards: Our Index Latest · RPI Rebased Latest · Gap Latest (+ subtitle = `[Latest Quarter With RPI]`). Line: `Quarter[quarter]` × Our Index + RPI Rebased, constant line at 100 (Analytics pane). **Smart narrative** in the text panel (Insert → Smart narrative), edited to 2 sentences. Column: `Quarter[quarter]` × Gap Pts.                                                                                                                                                             |
| **6 Town detail** (drill-through) | Deep dive on one town           | Page settings: **Drill through** field `Town[town]`, Keep all filters ON; a **Back** button at the right of the slicer strip. Cards: Transactions · Median Price · Median PSM · Town Growth Rank; title = `[Title Selected Town]`. Line: `Date[Month]` × Median PSM and Median PSM All Towns. Bar: `Sales[flat_type]` × Transactions. Table: `Date[Month]`, block, street_name, flat_type, storey_range, floor_area_sqm, resale_price – sorted newest first, data bars on price. |
| **Town tooltip**                  | Hover detail                    | Page information → **Allow use as tooltip**, Canvas: Tooltip (320 × 240), background `bg_tooltip_town.png`. Cards Median PSM + Town Growth Rank, line `Date[Year]` × Median PSM.                                                                                                                                                                                                                                                                                                                |
| **Validation** (hidden)           | Issue #17                       | Cards: Transactions, Median Price, Median PSM; table `Sales[flat_type]` × Median PSM; table `Town[town]` × Growth %, Town Growth Rank. Right-click the page tab → **Hide page**.                                                                                                                                                                                                                                                                                                                |

**Visual tips:** titles say the insight, not the chart type · at most 1 accent colour per chart · axis titles only where units are unclear · format numbers (S$, %) · turn off gridlines on bar charts · sort every bar chart by value.

## 6. Validate against Python (#17) – must match before presenting

Add this cell at the end of `03_analysis.ipynb` (it uses the same filtered rows as the report) and compare with the **Validation** page:

```python
# Validation numbers for Power BI (#17) - Power BI must show the same values
print(f"Transactions      : {len(df):,}")
print(f"Median price      : {df['resale_price'].median():,.0f}")
print(f"Median price/sqm  : {df['price_per_sqm'].median():,.2f}")
print(df.groupby('flat_type')['price_per_sqm'].median().round(2))

d0, d1 = df['month_date'].min(), df['month_date'].max()
first = df[df['month_date'] < d0 + pd.DateOffset(months=12)].groupby('town')['price_per_sqm'].median()
latest = df[df['month_date'] >= d1 - pd.DateOffset(months=11)].groupby('town')['price_per_sqm'].median()
check = ((latest / first - 1) * 100).round(1).sort_values(ascending=False).rename('growth_pct')
check.head(10)
```

| Check                                   | Python                      | Power BI        | Match? |
| --------------------------------------- | --------------------------- | --------------- | ------ |
| Transactions                            |                             |                 |        |
| Median price                            |                             |                 |        |
| Median price/sqm                        |                             |                 |        |
| 4 ROOM median price/sqm                 |                             |                 |        |
| Top town and its growth %               |                             |                 |        |
| Latest quarter: our index / RPI rebased | `quarterly_benchmark.csv` | Benchmark cards |        |

If a number differs: check the report-level flag filters, the `Date` relationship, and that no visual sums `rpi_index`.

## 7. Export and commit

- **File → Export → PDF** → `reports/group2_hdb_dashboard.pdf`
- Commit the `.pbix`, the PDF and this kit's PNGs/JSON on a branch `feature/14-powerbi`, PR with `Closes #14`, `Closes #15`, `Closes #16`, `Closes #17`.
