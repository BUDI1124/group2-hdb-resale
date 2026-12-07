# What drives HDB resale prices?

Generation JDEA – Interim Project (RR-P1) · **Group 2** · Interim presentation **14 Dec 2026**

A Python pipeline that retrieves HDB resale transactions and price indices from public REST APIs, cleans and analyses them in pandas (including an inflation adjustment with SingStat CPI), and feeds an interactive Power BI report.

**API → raw JSON → clean (pandas) → analyse (scipy, matplotlib) → Power BI (star schema, 32 DAX measures)**

## Business questions
| # | Question |
|---|---|
| Q1 | Which towns have the fastest resale price growth since 2017? |
| Q2 | How much does remaining lease affect price per sqm? |
| Q3 | What premium do buyers pay for higher floors? |
| Q4 | Which flat types and models hold their value best? |
| Q5 | How do our transactions compare with HDB's official Resale Price Index? |

## Key results (data retrieved 7 Dec 2026)
| | Result |
|---|---|
| Data | 246,395 resale transactions, Jan 2017 – Dec 2026 (246,394 after removing 1 flagged floor-area outlier); Dec 2026 is a partial month |
| Overall trend | Median price per sqm **+51%** (latest 12 months vs first 12 months); **+25% after 21% CPI inflation** (Oct 2026 dollars). Flat 2017–2020, rising 2020–2025, flat in the last 12 months |
| Q1 Towns | **Toa Payoh +76%** and Sembawang +75% grew fastest; Marine Parade slowest (+19%); median town +50% |
| Q2 Lease | More lease left goes with higher price/sqm (Spearman ρ 0.61); each extra lease year ≈ **+S$89/sqm** (4-room, same town, last 24 months) |
| Q3 Floors | vs floors 1–6 in the same town, flat type and year: **+6%** (7–12), **+15%** (13–24), **+53%** (25+) |
| Q4 Flat types | **4 ROOM +55%** grew most, 3 ROOM +43% least (common types); Model A led flat models (+67%) |
| Q5 Benchmark | Tracks HDB's Resale Price Index closely (r = 1.00, average gap 2.4 points); 2026-Q3: ours 155.6 vs RPI 151.2 |
| Validation | Power BI matches Python on all 5 checks (transactions, growth, real growth, fastest town, index) |

Full findings: [`reports/findings.csv`](reports/findings.csv) · charts: [`reports/figures/`](reports/figures/) · slides: [`reports/Group2_HDB_Interim_Presentation.pptx`](reports/Group2_HDB_Interim_Presentation.pptx)

## Data sources (REST APIs)
| Source | Dataset ID | Auth | Role |
|---|---|---|---|
| data.gov.sg – Resale flat prices from Jan 2017 | `d_8b84c4ee58e3cfc0ece0d773c8ca6abc` | API key (from `.env`) | Main fact table |
| data.gov.sg – HDB Resale Price Index (1Q2009 = 100), quarterly | `d_14f63e595975691e7c24a27ae4c07c79` | API key (from `.env`) | Benchmark, merged by quarter |
| SingStat Table Builder – Consumer Price Index, All Items (2024 = 100), monthly | `M213751` (series 1) | none (browser headers required) | Inflation adjustment: real prices in 02_clean |

Endpoint details, headers, parameters and response schema: [`docs/api_endpoints.md`](docs/api_endpoints.md).
Cleaned columns: [`docs/data_dictionary.md`](docs/data_dictionary.md).
Licence: Singapore Open Data Licence. Source: Housing & Development Board via data.gov.sg.

## Folder structure
```
src/            api_client.py – reusable requests client: retries, throttling, resumable paging
notebooks/      00_get_data → 01_inspect → 02_clean → 03_analysis
tests/          pytest tests for the API client (12 tests)
data/raw/       raw API responses (JSON/CSV) – not committed, recreate with 00_get_data
data/clean/     output of 02_clean (32 columns) – not committed
reports/        findings.csv, figures/, slides + speaker notes, powerbi_kit/ (backgrounds, theme)
docs/           API docs, data dictionary, charter, BUILD_GUIDE, scripts:
                build_report.py (Power BI pages), update_model_cpi.py (model), set_roadmap_dates.ps1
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
| Sprint 2 – Clean and analyse | 23 Nov – 4 Dec 2026 | One validated dataset and answers to Q1–Q5 | Done (PR #21, #22; CPI added 7 Dec) |
| Sprint 3 – Report and slides | 1–11 Dec 2026 | Power BI report, Python check, Deliverables Checklist, slides | Report, validation and slides done; checklist in progress |
| Interim presentation | 14 Dec 2026 | 20 min (5 min each) + 5 min Q&A | |
