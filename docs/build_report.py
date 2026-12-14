"""Recreate the project report from the release evaluation and browser captures."""

import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.utils import simpleSplit
from reportlab.lib.pagesizes import A4

scores = json.loads(Path("docs/evaluation.json").read_text())
manifest = json.loads(Path("data/manifest.json").read_text())
paper = Path("docs/CricIQ-Project-Report.pdf")
W, H = A4
doc = Canvas(str(paper), pagesize=A4, pageCompression=1)
doc.setTitle("CricIQ | Forecasting limited-overs cricket")
doc.setAuthor("CricIQ project")
ink, navy, teal, muted, lime, pale, white = (
    "#0D1B2B",
    "#132C40",
    "#007A76",
    "#445B6C",
    "#B1F957",
    "#E9F3F3",
    "#FFFFFF",
)
L = 43
R = W - L
U = R - L
y = 0
num = 1


def rect(x, top, w, h, c):
    doc.setFillColor(HexColor(c))
    doc.rect(x, H - top - h, w, h, fill=1, stroke=0)


def txt(x, top, s, n=11, c=ink, font="Helvetica", align="left"):
    doc.setFillColor(HexColor(c))
    doc.setFont(font, n)
    {
        "left": doc.drawString,
        "right": doc.drawRightString,
        "mid": doc.drawCentredString,
    }[align](x, H - top, str(s))


def line(x, y, x2, y2, c="#CDDCE1", width=0.8):
    doc.setStrokeColor(HexColor(c))
    doc.setLineWidth(width)
    doc.line(x, H - y, x2, H - y2)


def start(section, title):
    global y, num
    if y > 788:
        print("Check layout", num, y)
    doc.showPage()
    num += 1
    rect(0, 0, W, 7, teal)
    txt(L, 40, "CricIQ", 14, ink, "Helvetica-BoldOblique")
    txt(R, 40, section.upper(), 9, teal, "Helvetica-Bold", "right")
    line(L, 56, R, 56)
    txt(L, 99, title, 25, ink, "Helvetica-Bold")
    y = 128
    line(L, 790, R, 790)
    txt(
        L,
        811,
        "CRICIQ     /     APPLIED MACHINE LEARNING                                      DECEMBER 2026",
        8,
        muted,
        "Helvetica-Bold",
    )
    txt(R, 811, f"{num:02}", 10, teal, "Helvetica-Bold", "right")


def para(s, size=11, colour=muted):
    global y
    if num in (6, 8, 9) and size == 11:
        size = 10.3
    for l in simpleSplit(s, "Helvetica", size, U - 1):
        txt(L, y, l, size, colour)
        y += size * 1.46
    y += 10


def h(s):
    global y
    y += 7
    txt(L, y, s, 14, ink, "Helvetica-Bold")
    y += 22


def formula(s):
    global y
    rect(L, y - 9, U, 31, pale)
    rect(L, y - 9, 3, 31, teal)
    txt(L + 12, y + 10, s, 10, teal, "Courier-Bold")
    y += 43


def table(rows, widths, size=9, height=23):
    global y
    for i, row in enumerate(rows):
        rect(L, y - 10, U, height, navy if i == 0 else pale if i % 2 else "#F6F9FA")
        x = L
        for j, (s, width) in enumerate(zip(row, widths)):
            font = "Helvetica-Bold" if i == 0 or j == 0 else "Helvetica"
            n = min(size, (width - 10) / max(0.1, doc.stringWidth(str(s), font, 1)))
            txt(
                x + 7 if not j else x + width - 7,
                y + height * 0.5 - 7,
                s,
                n,
                white if not i else ink,
                font,
                "left" if not j else "right",
            )
            x += width
        y += height - (1.5 if num in (6, 8, 9) else 0)
    y += 12


def picture(path, w=U, maxh=367):
    global y
    im = ImageReader("docs/screens/" + path + ".png")
    iw, ih = im.getSize()
    scale = min(w / iw, maxh / ih)
    x = (W - iw * scale) / 2
    doc.drawImage(
        im, x, H - y - ih * scale, width=iw * scale, height=ih * scale, mask="auto"
    )
    y += ih * scale + 23


def flow(steps):
    global y
    n = len(steps)
    g = 19
    w = (U - (n - 1) * g) / n
    for i, (a, b) in enumerate(steps):
        x = L + (w + g) * i
        rect(x, y - 6, w, 53, navy if i % 2 == 0 else teal)
        txt(x + w / 2, y + 15, a, 10, white, "Helvetica-Bold", "mid")
        txt(x + w / 2, y + 32, b, 8, white, "Helvetica", "mid")
        if i < n - 1:
            xx = x + w
            line(xx + 2, y + 20, xx + g - 3, y + 20, teal, 1.2)
            for j in (-1, 1):
                line(xx + g - 7, y + 20 + j * 4, xx + g - 3, y + 20, teal, 1.2)
    y += 68


def percent(x):
    return f"{100 * x:.1f}%"


def champion(k):
    return scores[k]["reports"][0]


rect(0, 0, W, H, ink)
txt(L, 65, "CRICIQ     /     FINAL-YEAR PROJECT REPORT", 10, lime, "Helvetica-Bold")
txt(L, 154, "CricIQ", 66, white, "Helvetica-BoldOblique")
txt(L, 209, "Forecasting limited-overs cricket", 28, white, "Helvetica-Bold")
txt(L, 241, "Match prediction, player analysis and simulation", 15, "#A4CDDA")
doc.drawImage("public/stadium.png", 0, H - 516, W, W / 3, mask="auto")
for i, (n, label) in enumerate(
    [
        ("7,517", "Retained matches"),
        ("8", "Candidate classifiers"),
        ("10,000", "Simulated matches per run"),
    ]
):
    txt(L + 169 * i, 592, n, 26, lime, "Helvetica-Bold")
    txt(L + 169 * i, 615, label, 10, white)
line(L, 702, R, 702, "#305064")
txt(L, 735, "DATA WINDOW", 9, lime, "Helvetica-Bold")
txt(L, 758, "27 June 2002 to 11 December 2026", 12, white)
txt(R, 735, "EVALUATION VERSION", 9, lime, "Helvetica-Bold", "right")
txt(R, 758, "20261212T191135Z", 12, white, "Helvetica", "right")

start("01    Research overview", "What can a match state tell us?")
h("Abstract")
para(
    "CricIQ estimates the chance of victory before play and during each innings. It combines men's limited-overs scorecards, rolling player records, Elo ratings and live inputs. Eight classifiers compete on a later validation period for each of six tasks. Separate regression models estimate totals and player contributions. The application runs on a local Windows computer with no subscription."
)
para(
    f"On held-out matches, the selected pre-match models achieved {percent(champion('T20 / Pre-match')['accuracy'])} accuracy in T20 and {percent(champion('ODI / Pre-match')['accuracy'])} in ODI. Live accuracy was higher when the target was available. Individual outcomes and early score estimates remained difficult to forecast."
)
h("Problem statement")
para(
    "Comparing a team's win percentage with a chase forecast mixes different information sets. A useful system must identify the prediction moment, preserve the chronology of historical features, quantify uncertainty and expose how much of a result depends on assumptions."
)
h("Project objectives")
para(
    "1. Reconstruct historical team and player state without using scorecard outcomes from the prediction date.\n2. Compare calibrated classification probabilities and score errors on later data.\n3. Provide a transparent local workflow for lineups, player comparisons, match scenarios and tournament outcomes.\n4. Deliver the same model artifacts and data to the evaluator through an offline application."
)
h("Reading the report")
table(
    [
        ["Sections", "Topics"],
        ["02 to 04", "Literature, sources and feature design"],
        ["05 to 07", "Architecture, evaluation method and results"],
        ["08 to 10", "Simulation design, product views and quality checks"],
        ["11 to 12", "Interpretation, viva preparation and references"],
    ],
    [130, U - 130],
    10,
    24,
)

start("02    Literature review", "From run totals to probabilities")
h("Forecasting a game in progress")
para(
    "Bailey and Clarke [1] combine historical ODI regressions with the score available as an innings unfolds. Their work motivates separate treatment of starting conditions and observed progress. A chase introduces a known stopping threshold, so CricIQ dedicates a model to it. The earlier research covers a different historical period and scoring environment, which precludes a direct accuracy comparison."
)
h("Model families")
para(
    "Logistic regression estimates a linear log odds function after standardization. It provides an interpretable benchmark. Random forests [2] reduce variance by averaging trees over resampled observations. Extra Trees [3] introduces randomized split thresholds. Both can represent interactions such as a particular combination of wickets lost and balls remaining."
)
para(
    "Gradient boosting fits successive corrections. XGBoost [4] regularizes the tree objective and LightGBM [5] uses a leaf-wise approach. A multilayer perceptron with 32 and 12 hidden units provides a nonlinear alternative. A soft-voting ensemble averages the seven raw probabilities. Extra complexity has to justify itself on a later validation period."
)
h("Calibration and explanations")
para(
    "Guo and colleagues [6] show how confidence can diverge from accuracy in neural classifiers. CricIQ uses a held-out sigmoid map for every candidate. Calibration is evaluated again on the final block, where drift can weaken its effect."
)
para(
    "Lundberg and Lee [7] frame explanations as additive feature attributions. The lab reports XGBoost TreeSHAP magnitudes on validation examples. The match view samples 24 feature permutations around a training-median reference for the actual deployed classifier. Its signed contributions are approximate percentage point shifts. Correlated inputs and the chosen baseline affect them."
)
h("Research question")
para(
    "Does observing target pressure improve discrimination enough to justify a separate live model? The evaluation compares metrics by stage and identifies the sample unit and selection effects behind that comparison."
)

start("03    Dataset and preprocessing", "Which matches enter the study?")
para(
    "Five Cricsheet JSON archives [8] form the core sample. The application also identifies 301 T20 World Cup and 219 ODI World Cup matches within the international records. These subsets share format-level training data. No match is counted twice in the totals."
)
rows = [["Archive", "Downloaded", "Retained", "Excluded", "Retention"]]
for k in ("T20I", "ODI", "IPL", "BBL", "PSL"):
    t = manifest[k]
    a, b = t["archive"], t["retained"]
    rows.append([k, f"{a:,}", f"{b:,}", a - b, percent(b / a)])
rows.append(["All archives", "8,575", "7,517", "1,058", percent(7517 / 8575)])
table(rows, [108, 111, 93, 93, 104], 10, 25)
h("Inclusion criteria")
para(
    "Each match needs two regulation innings, a decided winner, named squads, six-ball overs and a full scheduled quota of 20 or 50 overs. Method-adjusted outcomes, ties, no results, miscounted overs, penalty-run flags and inconsistent totals are excluded. Full early chases and all-outs are valid. The resulting sample describes uninterrupted decided games."
)
h("Transformation")
para(
    "The cleaner orders games by date and identifier, reconciles selected franchise name changes, trims venue suffixes and links player names through Cricsheet IDs. It preserves a compact row per match in a compressed JSON Lines file. Player rows record runs, balls, boundaries, bowling figures and dismissals. The original ZIPs and SHA-256 manifest permit checks against the source."
)
para(
    "Wides and no-balls do not consume legal balls. Wides are excluded from balls faced. Bowler costs include bat runs, wides and no-ball extras. Run-outs do not credit a bowler. Team totals include extras."
)
h("Metadata and attribution")
para(
    "The PSL register [9] and selected public player profiles supplement role and country evidence at lineup time only. This auxiliary table is separate from predictive training. Cricsheet data is available under ODC-By 1.0. The archive has uneven coverage, including missing international fixtures."
)

start("04    Feature engineering", "Reconstructing the information set")
h("Team history")
para(
    "At the start of each date, feature generation reads only earlier records. All games on that date update the state together after feature extraction. Starting ratings are 1500. Both sides receive opposite rating changes after a result."
)
formula("E(A) = 1 / (1 + 10^((R_B - R_A)/400))    R_A <- R_A + 24(y - E(A))")
para(
    "The feature set includes historical win fraction, the last six results, head-to-head and ground records, wickets taken, scoring and conceding rates over up to 15 matches and the batting side's toss indicator. Six pseudo-games at a 50% prior shrink sparse team records. Home advantage uses a city and team-name heuristic. Venue runs, wickets and defending success proxy scoring conditions."
)
h("Phases and player form")
table(
    [
        ["Format", "Powerplay", "Middle", "Death", "Observation step"],
        ["T20", "Overs 1-6", "7-15", "16-20", "12 balls"],
        ["ODI", "Overs 1-10", "11-40", "41-50", "30 balls"],
    ],
    [83, 105, 88, 80, 153],
    10,
    24,
)
para(
    "These are fixed analysis windows, including for leagues with different official fielding restrictions. Player features use up to 30 prior appearances and recent five-game form. Lineup strength aggregates leading batting and bowling rates from the previous recorded side. A user-specified XI replaces that proxy for what-if forecasts. The eventual lineup and impact substitutions are never read from a future scorecard."
)
h("Live measurements")
formula("balls = 6 x overs + legal deliveries    CRR = 6 x runs / balls")
formula("RRR = 6 x (target - runs) / balls left    strike rate = 100 x R / B")
para(
    "Economy is six times runs conceded divided by legal balls bowled. The live vector adds runs, wickets, balls left, target pressure, the observed batting pair and bowler history. Rate display is suppressed when its denominator is zero. Completed chases and all-outs use the result rules."
)

start("05    System design", "Architecture and persisted state")
h("Application architecture")
flow(
    [
        ("React UI", "Local assets"),
        ("FastAPI", "Validated REST"),
        ("Engine", "Features + models"),
        ("Response", "JSON, CSV, PDF"),
    ]
)
para(
    "The launcher binds Uvicorn to loopback, initializes SQLAlchemy, loads the current joblib artifact and builds format histories. Cached scenario and player queries avoid repeated computation. The same service delivers the production frontend and the offline API explorer."
)
h("Database ER diagram")
flow(
    [
        ("Match input", "1 JSON value"),
        ("Prediction", "1 stored row"),
        ("Result snapshot", "1 JSON value"),
    ]
)
table(
    [
        ["predictions", "SQL type", "Meaning"],
        ["id", "INTEGER PK", "Local unique prediction"],
        ["created", "VARCHAR", "UTC creation time"],
        ["favorite", "BOOLEAN", "Saved status"],
        ["match", "JSON", "Competition, teams, venue, toss, XI"],
        ["result", "JSON", "Version, probabilities, scores, explanations"],
    ],
    [120, 104, 285],
    9.5,
    22,
)
para(
    "One physical SQLite entity owns two embedded values. This keeps a saved forecast intact across model changes. An unrecorded preview creates no row. Raw matches, model artifacts and browser preferences live outside SQLite."
)
h("Data flow diagram")
flow(
    [
        ("Archives", "ZIP + registration"),
        ("Cleaner", "JSON Lines"),
        ("Training", "Dated partitions"),
        ("Model files", "Version + metrics"),
    ]
)
flow(
    [
        ("User state", "Team / score"),
        ("Inference", "Cached features"),
        ("History", "SQLite record"),
        ("Report", "CSV or PDF"),
    ]
)
para(
    "Retraining runs in a background thread with a single-job guard. The previous model serves predictions until the replacement metrics and weights are written. The current version pointer is replaced atomically."
)

start("06    Experimental design", "Training and model selection")
para(
    "Each format and stage has independent chronological boundaries. The first approximately 65% fits candidates, the next 10% fits calibration, the following 10% ranks candidates by log loss and the last 15% measures performance. Moving cutoffs to day boundaries keeps all snapshots from a match together."
)
rows = [["Task", "Fit", "Calibrate", "Validate", "Test", "Test begins"]]
for key in sorted(scores):
    q = scores[key]
    rows.append([key, *[f"{x:,}" for x in q["sizes"]], q["dates"][3]])
table(rows, [130, 66, 74, 74, 67, 98], 9, 23)
h("Probability calibration")
formula("q = 1 / (1 + exp(-(a p + b)))    Brier = mean((q - y)^2)")
para(
    "A logistic model maps the raw probability p to q. Log loss is the negative mean of y log(q) + (1-y) log(1-q). These two proper scores reward honest uncertainty. Model Lab plots mean predictions against observed frequencies in up to eight quantile bins. Each candidate has its own calibration fit."
)
h("Interpretation of the endpoint")
para(
    "The positive class is the current batting side winning, or the first batting team before play. Offline pre-match evaluation conditions on the toss and batting order. A pre-toss forecast averages equally over the four possible toss scenarios. Manual live predictions average the two toss indicators for the selected batting order."
)
para(
    "Player regressions require three prior appearances. Runs and wickets are per appearance, including zero contributions. Strike rate excludes rows without a ball faced. XGBoost regression uses the first block for fitting and combines both intermediate blocks for residual quantiles. The player rows above describe the split before that combination."
)

start("07    Results", "Which classifiers generalize?")
para(
    "Tables report held-out results. Rows within each pre-match table follow validation log loss. Each model sees the same features and test dates within its task. A 0.5 threshold defines predicted wins."
)


def classification(name, items):
    h(name)
    rows = [
        [
            "Candidate",
            "Val. loss",
            "Acc.",
            "Prec.",
            "Recall",
            "F1",
            "AUC",
            "Loss",
            "Brier",
        ]
    ]
    for r in items:
        rows.append(
            [
                r["name"],
                *[
                    f"{r[k]:.3f}"
                    for k in (
                        "validation",
                        "accuracy",
                        "precision",
                        "recall",
                        "f1",
                        "auc",
                        "loss",
                        "brier",
                    )
                ],
            ]
        )
    table(rows, [119, 54, 47, 47, 47, 45, 48, 52, 50], 8.5, 21)


classification(
    "T20 pre-match   /   813 test matches", scores["T20 / Pre-match"]["reports"]
)
classification(
    "ODI pre-match   /   320 test matches", scores["ODI / Pre-match"]["reports"]
)
h("What the ranking means")
para(
    "Extra Trees had the lowest validation log loss in both pre-match tasks. A different candidate may have performed better on the final block. Reselecting after seeing that block would bias the reported comparison. The T20 sample mixes leagues and international matches, so this accuracy cannot be assigned to any one league."
)
para(
    "Precision is TP / (TP + FP). Recall is TP / (TP + FN). F1 is their harmonic mean. ROC-AUC measures how often a random positive ranks ahead of a negative. The full six-task candidate results, confusion matrices, reliability bins and score residuals are in evaluation.json."
)

start("07    Results", "Live predictions and score errors")
rows = [["Stage", "Selected classifier", "Accuracy", "F1", "AUC", "Loss", "Brier"]]
for f in ["T20", "ODI"]:
    for stage in ["First innings", "Chase"]:
        k = f + " / " + stage
        r = champion(k)
        rows.append(
            [
                k,
                r["name"],
                percent(r["accuracy"]),
                *[f"{r[key]:.3f}" for key in ["f1", "auc", "loss", "brier"]],
            ]
        )
table(rows, [113, 116, 63, 50, 54, 55, 58], 9, 24)
para(
    "The chase models rank outcomes more accurately. They observe the target, remaining deliveries and rate margin. Live test rows are correlated snapshots. Long innings produce more rows, and completed games leave the risk set. The numbers do not imply the same performance just after the toss or in a specific over."
)
h("XGBoost regression results")
rows = [["Task", "Target", "Rows", "MAE", "RMSE", "R-squared", "Coverage"]]
for k in sorted(scores):
    for name, r in scores[k]["regression"].items():
        rows.append(
            [
                k,
                name,
                r["n"],
                f"{r['mae']:.2f}",
                f"{r['rmse']:.2f}",
                f"{r['r2']:.3f}",
                percent(r["coverage"]),
            ]
        )
table(rows, [120, 75, 52, 57, 65, 70, 70], 9, 22)
para(
    "MAE averages absolute error. RMSE is the square root of mean squared error. R-squared compares squared error against a constant test mean. Live regressions predict additional runs. Player strike rate is expressed per 100 balls."
)
h("Interval performance")
para(
    "The lower and upper residual quantiles target the central 80% of errors. ODI pre-match coverage slipped to 69.7%, with a mean error near 58 runs and R-squared of 0.052. Treat score bands as descriptive. Unknown batting order widens the display using both conditional estimates. Future work should recalibrate by time and venue type."
)

start("08    Scenario design", "From forecasts to simulations")
h("A single match")
para(
    "The simulator runs 10,000 draws at the chosen venue with a fixed batting order. If the toss or decision is unknown it samples that input once for the scenario. The innings regressor sets the scoring level. The calibrated pre-match probability tilts that level for the two sides."
)
para(
    "Each phase has empirical frequencies for zero through six runs and a wicket. The generator rescales scoring and wicket weights, samples events and stops at the quota, ten wickets or target attainment. One path becomes the replay. Strike rotates on odd scores and at over boundaries, with five bowlers in rotation. Partnerships and boundaries reconcile to that path."
)
para(
    "This is a simplified event model. Every generated step consumes one legal delivery, extras are absorbed into event weights, and wickets carry zero runs. Ties are reported separately. Simulated frequencies may differ from the calibrated classifier. The simulation has no independent accuracy estimate."
)
h("Tournament probabilities")
para(
    "Each of 2,000 draws uses a single round robin, two points per win, first versus fourth and second versus third in the semifinals, then a final. Locked league results override random winners. A win probability matrix drives the draws. Conditional score margins and chase lengths come from a separate heuristic generator. Teams are sorted on points and unrounded net run rate, with random tie breaking thereafter."
)
formula("NRR = 6 x (total runs for / balls faced - runs against / balls bowled)")
para(
    "Denominators are summed across the group stage. All-outs use the full allocated quota [10]. A successful chase uses actual balls faced. No weather adjustments or no-results are modeled. Playoff, final and title shares are separate probabilities."
)
h("Lineup optimization")
para(
    "An integer program selects 11 players from recent candidates. It rewards projected runs plus 25 runs per expected T20 wicket or 31 in ODIs, discounted by recency rank. The weights are design choices. It requires keeper cover, five bowling options and six non-specialist-bowlers. It prefers an all-rounder where feasible. Known overseas players are limited to four for IPL, three to four for PSL and three for BBL [11-13]."
)

start("09    Application views", "The match workspace")
picture("match")
h("Pre-match demonstration")
para(
    "The initial view shows a real inference for Pakistan and India in Dubai. Change teams, choose the toss, or edit a side's XI. A saved result retains its inputs and model version, while reopening the scenario computes a fresh estimate. The two teams' recent outcomes run from oldest to newest."
)
para(
    "The cyan histogram is the observed distribution of calibration and validation score errors translated by the expected score. It summarizes model uncertainty across historical situations. The two-color bar divides predicted wins between teams."
)
h("Desktop, tablet and mobile")
para(
    "The layout uses a collapsible sidebar, responsive inputs and separate layouts for narrow screens. Captures in docs/screens include 390-pixel and 820-pixel views. Player photography and team artwork credits accompany the project in CREDITS.md."
)

start("09    Application views", "Following a chase")
picture("live")
h("Manual state updates")
para(
    "This screenshot uses a hypothetical match state. Changing wickets, runs or legal deliveries sends a validated request. A history point is retained at each entered position, and revising an earlier over removes its later trail. An optional import reads a compatible JSON scoreboard on request."
)
para(
    "The expected final score is an independently fitted mean. A team can have a better than even chance of winning while its mean score is below the target, since heavy losses can extend farther below the target than wins extend above it."
)
h("Reading the graph")
para(
    "A horizontal trail with one point represents a single observation. The chart interpolates between entered observations only. Model performance immediately before the final ball should be interpreted cautiously because training snapshots are spaced 12 or 30 deliveries apart."
)

start("09    Application views", "The player comparison")
picture("players")
h("Historical scope")
para(
    "The image compares historical format profiles. The appearance date is shown for the selected team. The model does not use present-day roster eligibility. A forecast for a former player represents a hypothetical selection against the specified opposition."
)
para(
    "The career panel is calculated from the retained archive. A venue filter narrows it to one ground. Batting average uses dismissals. A dash means there is no usable denominator. Recent form records the last ten appearances and uses run standard deviation to describe variability, including matches without a batting opportunity."
)
h("Limits of the player models")
para(
    "Runs, wickets and strike rate are noisy at appearance level. In particular, ODI strike rate explains little variation. Team balance and batting order change opportunity. Use the estimates for scenario comparison, alongside sample sizes and raw records."
)

start("10    Verification", "What was tested?")
h("Data, learning and probability checks")
para(
    "The release stores hashes for each source archive. The training run generated eight evaluation bundles, including two player bundles. Model Lab retraining was started through the REST endpoint and ran to completion. Integration checks compared candidate rankings with validation loss, summed confusion-matrix cells and checked the selected model version."
)
h("API and consistency tests")
para(
    "tests/api_test.py exercises the seven competition selections. It checks team-swap symmetry with unknown toss, known batting order, live score arithmetic, invalid over notation, automatic XIs, scorecard accounting, histogram counts, locked tournament outcomes, saved history, PDF and CSV responses, and deletion."
)
h("User interface")
para(
    "tests/browser.mjs drives Chrome through the production frontend. It covers the eleven navigation destinations, history, selectors, lineup suggestion, player comparison, chart tabs, score editing, a controlled JSON feed response, report download, tournament reruns, model diagnostics, local preferences and the offline OpenAPI screen. Width checks cover 390 and 820 pixels in addition to the 1440-pixel desktop walkthrough."
)
h("Operating assumptions")
para(
    "The desktop package targets 64-bit Windows, launches a local server and stores data in a writable directory. Installation checks and browser tests were performed on the build computer. A separate clean Windows image, paid feed and real-time field deployment were outside the experiment."
)
h("Reproducing the results")
para(
    "Extract the full package and launch Start CricIQ.cmd. The compressed historical summaries are sufficient to refit the models. For reconstruction, run the preparation module against the frozen archives. The README gives commands and environment settings. The evaluation snapshot contains all candidate scores. Updating the archives or numerical libraries may change the results."
)

start("11    Discussion and viva", "Limitations and future work")
h("Threats to validity")
para(
    "Historical data is incomplete. Excluding weather-adjusted matches and ties selects a narrower population. A team's recent form is based on retained results only. Calendar changes, neutral grounds and renamed venues introduce drift. Ground names are normalized conservatively. Pitch and home signals are imperfect proxies. Injury, weather and verified team sheets are unavailable."
)
para(
    "The roster pool includes past members. National-team appearances and selected public registrations do not establish citizenship or franchise eligibility in every season. Verify overseas status, emerging-player rules, draft eligibility and substitutions independently. The tournament mode is a common scenario format that differs from official season schedules."
)
h("Future work")
para(
    "Run rolling-origin evaluations with confidence intervals clustered by match. Evaluate pre-toss and post-toss forecasts separately on newly arriving fixtures. Introduce date-stamped roster availability, direct pitch and weather observations and a competing-risks model for wickets and extras. Test player forecasts against role-specific baselines and compare interval coverage by competition."
)
h("Conclusion")
para(
    "The clearest signal in this study is the combination of a known target and remaining resources. Extra Trees wins the pre-match validation comparison in both formats. Logistic regression remains competitive in ODI live play. Large score errors and narrow ODI coverage justify exposing uncertainty alongside every estimate."
)
h("Viva questions")
para(
    "Why chronological splits? Random shuffling could train on future form or adjacent snapshots of the same match. Whole dates stay in one partition."
)
para(
    "Why log loss? It evaluates probability quality and strongly penalizes confident mistakes. Accuracy alone treats a 51% and 99% winning forecast alike."
)
para(
    "Does a SHAP value imply causation? No. It describes model behavior under a reference distribution. Features can share information and causal effects would require a separate design."
)

start("12    References", "Further viva questions and sources")
para(
    "Why is 12.4 overs equal to 76 balls? The digit after the point counts legal deliveries in the unfinished over. Twelve completed overs account for 72 balls."
)
para(
    "Why can the two simulators disagree with the match predictor? One samples phase events and the other uses a probability matrix with conditional scores. Their assumptions and random variation differ."
)
para(
    "How is the best model deployed? Validation loss determines the selected candidate. Its calibrator and the regression model are serialized together. The test block measures generalization."
)
h("Selected references and official sources")
refs = [
    (
        "Bailey & Clarke (2006). Predicting the Match Outcome in One Day International Cricket Matches, while the Game is in Progress. Journal of Sports Science and Medicine.",
        "https://pubmed.ncbi.nlm.nih.gov/24357940/",
    ),
    (
        "Breiman (2001). Random Forests. Machine Learning 45, 5-32.",
        "https://doi.org/10.1023/A:1010933404324",
    ),
    (
        "Geurts, Ernst & Wehenkel (2006). Extremely randomized trees. Machine Learning 63.",
        "https://doi.org/10.1007/s10994-006-6226-1",
    ),
    (
        "Chen & Guestrin (2016). XGBoost, a scalable tree boosting system. KDD.",
        "https://arxiv.org/abs/1603.02754",
    ),
    (
        "Ke et al. (2017). LightGBM, a highly efficient gradient boosting decision tree. NeurIPS.",
        "https://papers.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html",
    ),
    (
        "Guo et al. (2017). On Calibration of Modern Neural Networks. ICML, PMLR 70.",
        "https://proceedings.mlr.press/v70/guo17a.html",
    ),
    (
        "Lundberg & Lee (2017). A Unified Approach to Interpreting Model Predictions. NeurIPS.",
        "https://papers.nips.cc/paper/2017/file/8a20a8621978632d76c43dfd28b67767-Paper.pdf",
    ),
    (
        "Cricsheet. Ball-by-ball match archives and JSON documentation. ODC-By 1.0.",
        "https://cricsheet.org/downloads/",
    ),
    (
        "Pakistan Super League. HBL PSL players registration list.",
        "https://psl-t20.com/hbl-psl-players-registration-list/",
    ),
    (
        "ICC. Tournament playing conditions, clause 16.11.6, net run rate.",
        "https://images.icc-cricket.com/image/upload/prd/fcza6gcre5ylexpq73kx.pdf#page=25",
    ),
    (
        "PCB. HBL PSL 2026 playing conditions, clause 1.2.",
        "https://psl-t20.com/wp-content/uploads/2026/03/Playing-Conditions-PSL-11-2026.pdf",
    ),
    (
        "BCCI. IPL 2024 match playing conditions, clause 1.2.",
        "https://documents.iplt20.com/bcci/documents/1740994305548_1710742982442_TATA%20IPL%202024%20Match%20Playing%20Conditions%20.pdf",
    ),
    (
        "Cricket Australia. Big Bash overseas pre-signing rule explained.",
        "https://www.cricket.com.au/news/4050809/",
    ),
]
for i, (ref, url) in enumerate(refs, 1):
    top = y
    para(f"[{i}]   {ref}", 9.6, teal)
    doc.linkURL(url, (L, H - y + 12, R, H - top + 12), relative=0)
para(
    "Select any numbered entry to open its source. Image credits, the archive license, training metrics and full-resolution screenshots are included in the project folder.",
    9,
)
print("Pages", num, "last baseline", y)
doc.save()
