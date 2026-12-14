<p align="center"><img src="public/logo.svg" width="78" alt="CricIQ cricket ball"></p>

<h1 align="center">CricIQ</h1>

<p align="center"><strong>Cricket forecasting, player analysis and match simulation for T20 and ODI cricket.</strong></p>

<p align="center">
  <a href="#screenshots">Screenshots</a> ·
  <a href="#model-results">Model results</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/CricIQ-Project-Report.pdf">Project report</a>
</p>

![CricIQ match predictor showing a hypothetical Pakistan versus India T20 in Dubai, with win probabilities and an estimated first-innings score](docs/showcase/match.png)

**Pakistan need 54 runs from 36 balls. How much do four wickets change the chase?** In a hypothetical T20 against India in Dubai, CricIQ estimates a **60.1%** chance of a Pakistan win at 111/3. Change only the wickets lost to seven and the estimate falls to **43.7%**. Both sides of the comparison use a target of 165 after 14 overs, with individual players unspecified.

Try it in **Live Predictor**. The app runs locally and uses **7,517 historical matches** from Cricsheet. It covers the PSL, IPL, BBL, international T20s and ODIs, with dedicated views for both World Cups.

## Screenshots

Select a screenshot to inspect it at full size. [Open the mobile view](docs/showcase/mobile.png).

| Live chase | Player analytics |
| --- | --- |
| [![Pakistan chasing 165 at 111 for three, with win probability by over](docs/showcase/chase.png)](docs/showcase/chase.png) | [![Babar Azam and Virat Kohli career numbers, forecasts and recent form](docs/showcase/players.png)](docs/showcase/players.png) |
| **Match simulator** | **Tournament simulator** |
| [![Distribution of 10,000 simulated matches and ball-by-ball playback of one innings](docs/showcase/simulation.png)](docs/showcase/simulation.png) | [![Six-team scenario with sample standings and qualification chances](docs/showcase/tournament.png)](docs/showcase/tournament.png) |
| **Team comparison** | **Model Lab** |
| [![Pakistan and India head-to-head results, phase strengths and Elo trends](docs/showcase/teams.png)](docs/showcase/teams.png) | [![T20 chase model rankings, confusion matrix and calibration plot](docs/showcase/lab.png)](docs/showcase/lab.png) |

These captures come from the working app. Live scores are hypothetical inputs. The simulator samples fictional outcomes. The [image credits](docs/CREDITS.md) identify the artwork and player photos.

## Model results

The training pipeline compares eight classifiers per format and stage. It keeps matches from the same date together, builds historical features from earlier dates and separates training, probability calibration, validation and final testing. The classifier with the lowest **validation log loss** serves each task.

| Stage | T20 test accuracy | ODI test accuracy | Test unit |
| --- | ---: | ---: | --- |
| Pre-match, after the toss | 66.9% | 61.6% | 813 T20 and 320 ODI matches |
| First innings | 73.4% | 69.9% | 7,227 T20 and 2,777 ODI snapshots |
| Chase | 85.4% | 82.3% | 6,621 T20 and 2,461 ODI snapshots |

A chase forecast has access to the target, current score, wickets and balls left. A match can supply several live observations. The 85.4% figure therefore describes **T20 chase snapshots**, while a forecast before play has much less information. [Inspect the complete evaluation](docs/evaluation.json) for log loss, Brier scores, calibration, confusion matrices and regression errors.

**Built with** React, TypeScript, Tailwind CSS, Recharts, FastAPI, SQLite, SQLAlchemy, scikit-learn, XGBoost, LightGBM and SHAP.

## Quick start

### From the GitHub source

Use Windows x64 with Python 3.14 and Node.js 24 including npm. Extract the project or clone the repository into a writable directory. In PowerShell, run the following from the folder containing this README.

```powershell
.\Install.bat
& '.\Start CricIQ.cmd'
```

The first installation needs internet access for dependencies. It creates a local Python environment and builds the frontend. The cleaned dataset and fitted models are included, so you can run a forecast without retraining. Only load model files from a trusted copy of the project.

### From the portable Windows package

If your copy includes `runtime\python.exe` and `dist\index.html`, extract the complete package and double-click **Start CricIQ.cmd**. This edition includes Python and the compiled frontend and works offline.

Both editions open [127.0.0.1:8124](http://127.0.0.1:8124/). Leave the console open during use. Press **Ctrl+C** there to stop the server. See [Troubleshooting](TROUBLESHOOTING.md) for port, installation and extraction issues.

## Demonstration

- Open Match Predictor. Change the competition to choose a format. PSL, IPL, BBL, international T20 and T20 World Cup use T20 models. ODI and Cricket World Cup use ODI models. Teams require at least three retained games in that selection. International and league views include historical squads and former franchises.
- The opening forecast uses the selected teams and venue. Unknown toss inputs average the permitted scenarios equally. Edit the XI manually or request a recommendation. Choose **Predict Match** to add a record, then **Save prediction** to favorite it. The download icon reveals CSV and PDF. History can recover earlier forecasts.
- In Live Predictor choose the batting side first. A chase target of 165 means 165 to win. Try 84/2 after 10.0 overs, then change the score to 95/3 after 11.3. The trail tracks your entered states. An over has six legal balls. The prefilled values are a demonstration scenario.
- Match Simulator generates 10,000 outcomes per click. The replay and scorecards belong to one draw. Tournament Simulator uses 2,000 draws, a single round robin and a top-four knockout. A table is one sample and probabilities summarize all draws.
- Player Analytics compares historical format appearances, including league appearances for T20. Team Comparison shows format records. Playing XI generates a scenario from past selections. Confirm a keeper when records are sparse. Check real availability and league eligibility yourself before relying on an XI.
- In Model Lab, switch format and stage, then select a candidate to inspect its confusion matrix and reliability chart. **Retrain models** runs locally and replaces the active version after successful fitting. It uses the bundled dataset. Keep the process running during training.

## Data and provenance

Contains information from [Cricsheet](https://cricsheet.org/downloads/) made available under the [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/). See [bundled license](data/ODC-LICENSE.txt), [input hashes](data/manifest.json) and the [JSON specification](https://cricsheet.org/format/json/). This release condenses 8,575 men's games into 7,517 standard, decided matches, from 27 June 2002 through 11 December 2026. Coverage varies by competition and team. Qualifiers and league stages are excluded from the World Cup filters. The [PSL registration list](https://psl-t20.com/hbl-psl-players-registration-list/) supplements player metadata. It is used in the lineup tool only. [Asset credits](docs/CREDITS.md) include team marks, player photography, stadium artwork and other sources.

This is an independent educational application. It is not an official event feed or a squad certification service. See the [project report](docs/CricIQ-Project-Report.pdf) for evaluation, assumptions and viva questions. Test results for the selected models and all candidates are in [the frozen evaluation](docs/evaluation.json). Recent team records can change after a data refresh.

## Source layout

| Location | Purpose |
|---|---|
| `backend/prepare.py`, `backend/registry.py` | Download, integrity checks, delivery aggregation and player metadata |
| `backend/features.py` | Date-grouped histories, Elo, phases and player form |
| `backend/train.py` | Candidate comparison, calibration, regression and TreeSHAP |
| `backend/engine.py`, `backend/sim.py` | Serving, lineup optimization, Monte Carlo and tournaments |
| `backend/api.py`, `run.py` | Local REST service, SQLAlchemy, reports and launcher |
| `src/`, `public/`, `dist/` | React/TypeScript sources, local media and production build |
| `models/` | UTC-versioned evaluations, fitted joblib files and current version pointer |
| `data/`, `raw/` | Derived match summaries, registration links, local SQLite database and source archives |
| `tests/`, `docs/` | Integration tests, screenshots, project report and reproducibility material |

## Developer workflows

After installation, use PowerShell from the project root. Set the interpreter variable once per terminal session. The last two commands rebuild the web interface when you change its source.

```powershell
$python = if (Test-Path .\runtime\python.exe) { '.\runtime\python.exe' } else { '.\.venv\Scripts\python.exe' }
& $python -B run.py --check
npm.cmd ci
npm.cmd run build
```

For hot reload, leave the backend running on port 8124 and run `npm.cmd run dev`. The Vite development proxy routes API calls to the local backend. The app serves [interactive OpenAPI documentation](http://127.0.0.1:8124/docs) locally. Use [the schema](http://127.0.0.1:8124/openapi.json) for clients.

### Rebuild the dataset and models

Stop the server first. To refit on the included cleaned data, skip preparation. The optional preparation step downloads missing source archives or uses local copies in `raw/`. Setting `$env:REFRESH='1'` forces a new Cricsheet download. The source archives can change, so rebuilding from current downloads may produce different results.

```powershell
& $python -B -m backend.prepare
& $python -B -m backend.train
& '.\Start CricIQ.cmd'
```

After refreshing, restart to rebuild the in-memory histories. Keep a backup of the matching data and model version if switching between snapshots. Only load trusted joblib files.

### Integrations

Live Predictor accepts a user-initiated HTTP or HTTPS JSON import from a CORS-enabled endpoint. The payload looks like `{"runs":84,"wickets":2,"overs":"10.3","target":165}`. Omit the target for innings one. Choose matching teams and venue in the UI. Fetches run in the browser with credentials omitted. Do not put secrets in a URL. No external feed is contacted by default.

### Tests

Use a separate terminal for the test server. The tests create and delete local predictions and write screenshots. Point them to a disposable database.

```powershell
$env:CRICIQ_DB='data/qa.db'
$env:CRICIQ_PORT='8126'
& $python -B run.py --no-browser
```

In a second terminal, run the commands below. Install developer dependencies with `npm.cmd ci` for Playwright. Tests use an installed Chrome browser. Set `$env:BROWSER='msedge'` for Edge.

```powershell
$python = if (Test-Path .\runtime\python.exe) { '.\runtime\python.exe' } else { '.\.venv\Scripts\python.exe' }
& $python -B tests/api_test.py
& $python -B tests/lineups.py
npm.cmd test
```

Retraining is intentionally separate from the routine tests. Trigger it in Model Lab or post to `/api/retrain` and inspect `/api/models` until the job completes. Evaluations use the latest date block as test data, with earlier, separate blocks for fitting, calibration and model selection. The positive outcome is victory for the side batting at that stage, with pre-match results scored after the actual toss. Live metrics count snapshots. Multiple snapshots can come from one match.

