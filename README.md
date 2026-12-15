# India IPO Quant Intelligence

**Can institutional demand, investor behaviour and company fundamentals help predict the first traded price of Indian IPOs?**

[Read the 100-page textbook](reports/learning_handbook.pdf) · [Run the Python examples](reports/learning_examples.py) · [Inspect the forecasting methods](src/study.py) · [Review the tests](tests/)

This is a retrospective study of Indian mainboard and SME offerings. The local snapshot covers January 2018 through **14 December 2026**. It contains 1,730 listings, including 520 mainboard and 1,210 SME issues. Opening prices are observed for 514 and 1,119 respectively. The archive is incomplete, especially for older SME listings. The study covers listed offers and cannot describe the full population of withdrawn or failed offers.

## Start with the textbook

*Price discovery in Indian IPOs* has 15 chapters and one worked lesson per page. Select a topic on page 1 or use the PDF bookmarks. Every lesson has a term, a calculation, executable Python, an exercise with a solution and an interview question with a model answer. The examples include fictional cases and explicitly identified findings from the dated build.

| Pages | Focus |
| --- | --- |
| 1-12 | Capital markets, book building, share issuance and the first trade |
| 13-24 | Historical grey market premiums, subscription dynamics and anchor demand |
| 25-39 | Financial statements, relative valuation and discounted cash flow |
| 40-59 | Probability, market momentum, behavioural finance and 15 research factors |
| 60-75 | Statistical models, tree ensembles, CNNs, LSTMs and attention |
| 76-93 | Python, DuckDB, walk-forward testing, GitHub and local deployment |
| 94-100 | Glossary, case questions and research interviews |

Use a virtual environment from the repository root. The recorded local environment used Python 3.14 on Windows. The project targets Python 3.11 or newer. The lock file describes the Windows build and includes platform-specific packages.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m reports.learning_examples 39
python -m reports.learning_examples --offline
python -m handbook.verify
python -m pytest
~~~

The offline option executes 98 lessons without research data. Page 79 reads the local DuckDB archive and page 82 reads the saved forecasts. To run all 100, build the archive below and run `python -m handbook.verify --execute`. This compares every result with the published edition. A new vintage of the archive can change the answers. To typeset a new edition, review the dated figures, text and exhibits, then run `python -m handbook.render` followed by verification. The renderer uses Windows fonts or the full DejaVu family on Linux.

## What the test shows

The target is 100 times the ratio of opening price to issue price, less 100. The model sees the issue-close snapshot. The frozen test covers decision dates in 2025 and 2026 through the study cutoff. All entries in the table are mean absolute errors in percentage points. Lower is better.

| Segment | Test issues | Historical median | Ridge | CNN-LSTM | Ridge and XGBoost ensemble |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mainboard | 214 | 15.92 | 22.91 | 17.57 | 20.42 |
| SME | 462 | 22.44 | 30.21 | 21.83 | 29.42 |
| Combined | 676 | **20.38** | 27.90 | 20.48 | 26.57 |

Adding demand variables reduced Ridge error from 34.32 to 27.90 points. A paired bootstrap using 24 listing months gave a 95% percentile interval of 4.45 to 8.24 points for this reduction. The historical median still had lower pooled absolute error. The CNN-LSTM's pooled root mean squared error was 27.37 compared with 27.54 for the median. Treat small differences as exploratory. The comparison involves multiple models and a short test window.

A separate logistic model ranks issues with a test ROC AUC of 0.735. At a probability threshold of 0.50 it predicts a gain 673 times out of 676. It detects 414 of 414 gains and just 3 of 262 flat or negative openings. The model's practical usefulness depends on the decision threshold and relative costs of errors. These results do not estimate achievable portfolio returns.

**GMP remains an open question.** No authorised timestamped historical premium archive was available. The historical import accepts dated observations for completed listings only. The comparison with and without such features could not be estimated. Two local charts use labelled simulated paths. This project offers no live premium feed. See the [SEBI advisory of 23 November 2026](https://www.sebi.gov.in/sebi_data/attachdocs/nov-2026/1795441481174.pdf).

## How to reproduce the study

1. Review permissions and current availability with each provider. The [source list](src/sources.py) includes [the IPO verification archive](https://github.com/bebhuvan/ipo-performance-verification), [ipos.markets](https://ipos.markets/data), [The IPO List (theipolist.in)](https://theipolist.in/ipo-data), [IPO financial data](https://github.com/gagandt/ipo-ai), [market and institutional flows](https://github.com/aswinv90/indian-market-historical-data) and [Yahoo Finance](https://finance.yahoo.com/) index history. The [four dated news summaries](data/news.csv) link to their articles.
2. Retrieve approved inputs. The collector skips files it already has. It records URLs, download times and SHA-256 digests for new files. Downloads may be rate limited or revised. Check for missing and rejected responses before continuing. Preserve a local copy of the input vintage before a refresh.
3. Build snapshots, train models, generate figures and export the local interface. Commands below assume the necessary source files are available. They may take considerable time.

~~~powershell
python -m src.sources
python -m src.sources issues
python -m src.sources days
python -m src.sources prices
python -m src.stage
python -m src.features
python -m src.study
python -m src.figures
python -m api.main
python -m pytest
python -m uvicorn api.main:app --host 127.0.0.1 --port 8765
~~~

Open [the terminal](http://127.0.0.1:8765/) and [interactive API documentation](http://127.0.0.1:8765/docs) while the server is running. The offline export is `results/Terminal.html`. Keep it beside the figures directory. Restart the API after rebuilding its cached inputs.

| Route | Purpose |
| --- | --- |
| GET /api/issues | Filter by board, listing year, company query q and limit |
| GET /api/issues/{issue_id} | Retrieve one issue and its demand history |
| GET /api/models | Read scores by period, stage, target, model and board |
| GET /figures/{number}.png | Display a locally generated chart |
| POST /api/dcf | Value annual free cash flows in ₹ crore using decimal discount and growth rates, net debt inputs and shares in crore |

For the DCF lesson send `{"flows":[30],"rate":0.12,"growth":0.04,"debt":80,"cash":20,"shares_cr":10}`. The result is ₹31.50 per share.

## Research controls and limitations

- [Collection](src/collect.py) aligns listing dates and issuer identifiers. [Staging](src/stage.py) writes the database, exceptions and provenance records. The source archives are retrospective and not all first-publication timestamps can be verified.
- [Factors](src/features.py) are evaluated at the filing proxy, opening, calendar midpoint and close. These are end-of-day snapshots. Final demand is withheld at earlier stages. Past returns enter only when already observed. Nine of 15 factor definitions have observed close-stage values. Cash flow, concentration and grey market inputs remain incomplete. The four curated news summaries cannot support broad sentiment inference.
- [Regimes](src/regimes.py) use Gaussian mixtures estimated on pre-2023 dates and a five-state forward filter. [Sequence models](src/deep.py) use 14 calendar days with missingness indicators and quantile loss. The TFT label identifies a compact attention model inspired by Temporal Fusion Transformers. The default sentiment scorer is a small dictionary. FinBERT is an optional offline function requiring transformers and approved local weights.
- [Evaluation](src/study.py) runs validation in 2023 and 2024, a frozen 2025-2026 test, and separate rolling and expanding windows. Targets must mature before training. The summary metrics use eligible observations for each horizon. Historical median predictions use the pooled training cohort. The 5, 30, 90 and 180-session results are measured from the adjusted listing close.
- [Tests](tests/) use synthetic data in isolation. One integration check requires the local archive, forecasts and figures. The local run passed 20 tests with 94.97% statement coverage across the five modules selected in [pyproject.toml](pyproject.toml). The coverage floor is 85%.

Optional inputs in `data/private/` require source attribution and availability dates in YYYY-MM-DD format. See [the importer](src/features.py) for exact column sets. A historical premium entry needs id, observed, available, premium and source. A row with a later availability date must remain unavailable at earlier cutoffs. Do not distribute data, model inputs, the populated dashboard, or issue-level exports without permission. The public repository contains methods, teaching material and aggregate results. This work is intended for research and education.
