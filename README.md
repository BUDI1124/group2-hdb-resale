# What drives HDB resale prices?

Generation JDEA – Interim Project (RR-P1) · **Group 2** · Interim presentation **14 Dec 2026**

A Python pipeline that retrieves HDB resale transactions from public REST APIs, cleans and analyses them in pandas, and feeds an interactive Power BI report.

**API → raw JSON → clean (pandas) → analyse (scipy, matplotlib) → Power BI (star schema, 28 DAX measures)**

## Business questions
| # | Question |
|---|---|
| Q1 | Which towns have the fastest resale price growth since 2017? |
| Q2 | How much does remaining lease affect price per sqm? |
| Q3 | What premium do buyers pay for higher floors? |
| Q4 | Which flat types and models hold their value best? |
| Q5 | How do our transactions compare with HDB's official Resale Price Index? |

## Key results so far
| | Result |
|---|---|
| Data | 245,351 resale transactions, Jan 2017 – Nov 2026 (245,350 after removing 1 flagged floor-area outlier) |
| Overall trend | Median price per sqm **+51%** (latest 12 months vs first 12 months); flat 2017–2019, rising from 2020-Q3, flat again in the last 12 months (−0.2% YoY) |
| Q1 Towns | **Sembawang** grew fastest: **+75%** per sqm |
| Q2–Q4 | See `notebooks/03_analysis.ipynb` and `reports/findings.csv` |
| Q5 Benchmark | 2026-Q3 index (2017-Q1 = 100): ours **155.6** vs HDB RPI **151.2**, a gap of **4.4 points** |

## Data sources (REST APIs)
| Source | Dataset ID | Auth | Role |
|---|---|---|---|
| data.gov.sg – Resale flat prices from Jan 2017 | `d_8b84c4ee58e3cfc0ece0d773c8ca6abc` | API key (from `.env`) | Main fact table |
| data.gov.sg – HDB Resale Price Index (1Q2009 = 100), quarterly | `d_14f63e595975691e7c24a27ae4c07c79` | API key (from `.env`) | Benchmark, merged by quarter |
| SingStat Table Builder (optional) | CPI / household income | none | Inflation-adjusted prices |

Endpoint details, headers, parameters and response schema: [`docs/api_endpoints.md`](docs/api_endpoints.md).
Cleaned columns: [`docs/data_dictionary.md`](docs/data_dictionary.md).
Licence: Singapore Open Data Licence. Source: Housing & Development Board via data.gov.sg.

## Folder structure
```
src/            api_client.py – reusable requests client: retries, throttling, resumable paging
notebooks/      00_get_data → 01_inspect → 02_clean → 03_analysis
tests/          pytest tests for the API client (12 tests)
data/raw/       raw API responses (JSON/CSV) – not committed, recreate with 00_get_data
data/clean/     output of 02_clean – not committed
reports/        findings.csv, figures/, Power BI report, slides
docs/           API docs, data dictionary, backlog and roadmap scripts
```

## How to run
1. Clone the repo and open the folder in VS Code:
   `git clone https://github.com/BUDI1124/group2-hdb-resale.git`
2. Activate your conda environment and install the packages:
   `conda activate <your-env>` then `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and paste **your own** data.gov.sg API key on the same line as `DATA_GOV_SG_API_KEY=`. Never commit `.env`.
4. Select your environment as the notebook kernel, then run the notebooks **in order** (00 → 01 → 02 → 03) with **Restart & Run All**.
5. Run the tests: `pytest tests/`
6. Open the Power BI report and click **Refresh** to load the new `data/clean/` files.

## Team (Scrum roles)
| Name | Role | GitHub | Presents |
|---|---|---|---|
| Budi | Scrum Master, Data Engineer | [@BUDI1124](https://github.com/BUDI1124) | Introduction, API and pipeline |
| Jaydon | Data Engineer | [@JaydonChang](https://github.com/JaydonChang) | Power BI demo, next steps |
| Munirah | Product Owner, Data Analyst | [@munirahishak-ui](https://github.com/munirahishak-ui) | Analysis and findings |
| Zaki | BI Lead | [@Zaki-monsta](https://github.com/Zaki-monsta) | Cleaning, validation, challenges |

## Ways of working
- Backlog and sprints: GitHub Projects board **Group 2 Sprint Board** (Board = Kanban, Roadmap = Gantt timeline); sprints are GitHub milestones
- One branch per issue: `feature/<issue-no>-short-name`
- Pull request reviewed by a teammate; write `Closes #<issue-no>` in the PR so the card moves to Done
- **Definition of Done:** acceptance criteria ticked · notebook runs top to bottom · header comment (Purpose / Input / Output) · no secrets · results checked against Python · PR reviewed and merged · card moved to Done

| Sprint | Dates | Goal | Status |
|---|---|---|---|
| Sprint 1 – Setup and API | 16–24 Nov 2026 | Raw data retrieved through an authenticated, reusable API client | Done (PR #19) |
| Sprint 2 – Clean and analyse | 23 Nov – 4 Dec 2026 | One validated dataset and answers to Q1–Q5 | Done (PR #21, 03_analysis) |
| Sprint 3 – Report and slides | 1–11 Dec 2026 | Power BI report, Python check, Deliverables Checklist, slides | In progress |
| Interim presentation | 14 Dec 2026 | 20 min (5 min each) + 5 min Q&A | |
