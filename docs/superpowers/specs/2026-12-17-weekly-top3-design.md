# Weekly Top 3 Places to Ski: Design

Date: 2026-12-17
Status: draft, awaiting approval

## Intent

A very wealthy client opens the site once a week and wants one thing: the
**3 best places in the world to ski this week**. "Best" means good snow and
few people. We invent a metric that combines the two, show the top 3 with
the reasons behind each pick, and keep a history so the method can be
improved week over week and defended.

This is a course assignment. Being able to explain and defend every choice
matters as much as the code. Start simple, then iterate.

## Goals

- One page that shows this week's top 3, each with its snow score, crowd
  score and combined score, plus the full ranked table below.
- Two separate sub-metrics, **snow quality** and **crowdedness**, each 0–100,
  combined only at the end by a weighted sum (the user's pick).
- Every input is free, needs no API key, and is documented with a reason.
- Re-runnable weekly with one command; each run is saved, never overwritten.

## Non-goals

- Real hotel or flight prices (user chose a proxy; see Approaches).
- Live lift and trail status, resort-reported snow reports.
- Covering every resort on earth. A curated starter list is enough.
- Scheduling or automating the weekly run (a separate task).

## Anti-goals

- A score that just picks the most famous resorts every week. Crowd interest
  is measured against each resort's own normal, not in absolute terms.
- A resort with no snow making the top 3 because it is empty.
- Unexplained "magic numbers". Every weight and cap is written down with a
  reason in the report.

## Constraints

- Builds on the existing pipeline: Python scripts write to `ski.db`
  (SQLite), Quarto renders HTML, `index.html` is the home page.
- Open-Meteo, Wikimedia and Nager.Date are not on the cloud container's
  network allowlist. The weekly run happens on the user's machine. Tests use
  saved sample responses (fixtures), so they run anywhere.
- Wikimedia requires a descriptive User-Agent; reuse the repo's existing one.
- Test fixtures are written by hand from each API's documented response
  format (my call), so tests don't wait on a run from the user's machine.
  A first real run on the user's machine checks them.

## Approaches considered

### Crowd measure

1. **Real prices** (hotel/flight price vs baseline). Closest to the brief's
   example, but Amadeus closed its free self-service API in July 2026 and
   the replacements are paid. Rejected for cost and fragility.
2. **Proxy: holiday calendars + Wikipedia interest above normal.**
   **Chosen.** Free, works the same in every country, easy to explain.
   Holidays are when people *can* travel; above-normal pageviews show
   people *planning* to go.

### Combining the two scores

1. **Weighted sum. Chosen by the user.** Simplest to explain. Weights are
   the obvious lever for showing iteration.
2. Rank average. Robust to outliers, but throws away how big the gaps are.
   Kept as a **robustness check** shown in the report, not as the ranking.
3. Snow cutoff, then least crowded. Intuitive but a resort one point under
   the cutoff vanishes. Rejected; a softer version lives on as the
   "closed" rule below.

## The metric (v1)

**Timing (my call).** The pick looks ahead: "where should I ski this
coming week". The run happens on **Monday** (any time that day) and
`week_start` is that Monday. Holiday pressure is checked for that
Monday–Sunday. Snow uses the 7 days ending Sunday, meaning "conditions as
you arrive". (A snowfall forecast is a planned iteration.) Pageviews use the
7 days ending Sunday, since people look up a resort before they go. A run
on another day still labels the most recent Monday and uses the same
windows, so re-runs are comparable.

### Resorts

A hand-curated CSV, `data/resorts.csv`, about 25 resorts across North
America, Europe, Japan, and the Southern Hemisphere (Chile, Argentina,
New Zealand, Australia) so there are candidates all year. Columns:

| column | example | why |
|---|---|---|
| resort | Niseko United | display name |
| country | Japan | holidays, grouping |
| lat, lon | 42.86, 140.70 | weather lookup |
| elevation_m | 1000 | mid-mountain height for the weather lookup |
| wiki_title | Niseko | pageviews lookup |
| markets | JP;AU;CN | ISO-2 codes of the countries most visitors come from |

`elevation_m` matters: weather models average over a grid cell whose height
can be far below the slopes, and Open-Meteo corrects temperature and snow
when given a real elevation. `markets` always includes the resort's own
country; the rest is a judgement call written down in the CSV.

### Snow score (0–100, higher is better)

From the Open-Meteo forecast API (`past_days=7`), per resort:

- **Fresh snow**: total snowfall over the last 7 days.
  `fresh = min(cm / 50, 1) × 100`. 50 cm in a week is an excellent week;
  more is no better for ranking.
- **Base depth**: today's snow depth. `base = min(cm / 150, 1) × 100`.
  150 cm covers almost all terrain.
- **Cold**: mean daily high over the last 7 days. 100 at or below −2 °C,
  0 at or above +5 °C, linear between. Warm weeks mean slush or ice.

`snow = 0.5 × fresh + 0.3 × base + 0.2 × cold`

Fresh snow is weighted most because it is what makes a given *week* great;
base depth says whether the mountain is skiable at all; cold keeps it good.

**Closed rule:** if base depth is under 30 cm, the resort is marked closed
and can't be in the top 3 (it still appears in the full table, greyed).

### Crowd score (0–100, higher is more crowded)

- **Holiday pressure** (0–100): the week gets 100 if it overlaps a peak
  period for any of the resort's `markets` (from a hand-entered
  `data/peak_periods.csv`: Christmas–New Year, US Presidents' week,
  UK/French February breaks, Lunar New Year, Australian/NZ/Chilean July
  school holidays, and so on). Otherwise 50 if any market has a public
  holiday that week (Nager.Date API), else 0.
- **Interest above normal** (0–100): the resort's English Wikipedia views
  over the last 7 days divided by its average weekly views over the
  **same 5 weeks one year earlier** (the matching week ±2 weeks). A flat
  52-week average would make every resort look "above normal" in its own
  winter, so the score would hit the cap and stop telling resorts apart.
  Comparing with the same season last year removes that (my call). `interest = min(ratio × 50, 100)`, so a normal week
  scores 50 and double the usual interest scores 100. Comparing each
  resort with itself keeps famous resorts from always looking busy.

`crowd = 0.6 × holiday + 0.4 × interest`

Holidays get more weight because they are a direct cause of crowds; page
views are a noisier signal of intent.

### Combined score (0–100, higher is better)

`combined = 0.6 × snow + 0.4 × (100 − crowd)`

This is the user's weighted sum, rewritten so that it reads 0–100 with
higher meaning better (same ordering as `0.6·snow − 0.4·crowd`). Snow
weighs more because it is the reason to go at all; crowds adjust which
good-snow resort is best. Top 3 = highest combined among open resorts.

Ties are broken by higher snow score.

### Robustness check

The report also shows the top 3 under rank averaging, and under weights
0.5/0.5 and 0.7/0.3. If a resort stays in the top 3 under all of them, the
report says so. This is the main defence of the weights.

## Data and outputs

New tables in `ski.db`, keyed by `week_start` (ISO date) and `resort`, so
history accumulates:

- `resorts` (loaded from `data/resorts.csv`)
- `weekly_snow` (raw inputs: fresh_cm, depth_cm, mean_high_c, plus score)
- `weekly_crowd` (holiday flag and reason, views_7d, views_baseline, score)
- `weekly_scores` (snow, crowd, combined, rank, closed)

`weekly_scores` also stores `method_version` (e.g. `v1`) and the weights
used. Re-running the same week with the same version replaces those rows.
A new version adds rows beside the old ones and old weeks are never
re-scored, so the report can show how picks change as the method improves
(my call).

Code: one script per stage, matching the repo's style (`load_resorts.py`,
`fetch_snow.py`, `fetch_crowds.py`, `score.py`), and a `weekly.py` that
runs them in order. The scoring math lives in pure functions so it can be
tested without the network.

Report: new `weekly_top3.qmd`. Top: the 3 picks as cards (resort, country,
three scores, one line of "why", e.g. "48 cm fresh, no holidays in its
markets"). Below: the full table, a snow-vs-crowd scatter plot with the top
3 highlighted, the robustness check, and a "How the score works" section
with every formula and reason above. **This page becomes the home page**
(user's decision): `weekly_top3.html` is copied to `index.html`, with a link
to the existing country report (`ski_report.html`), which stays as its own
page. `weekly.py` ends by rendering and copying. README updated with the
weekly command.

## Planned iterations (not v1)

Recorded so the report can show the method improving:

- Add the next few days' snowfall forecast (the client is planning ahead).
- School holidays from OpenHolidays API (Europe) instead of hand entry.
- Google Trends as a second interest signal.
- Calibrate weights against a known busy week (e.g. Christmas) to check the
  crowd score rises where it should.

## Left to the builder

- The exact resort list and each resort's `markets`, within the shape above.
- The exact peak-period dates for the 2026–27 and 2027 seasons.
- Plot styling and card layout, consistent with the existing reports.
- Handling of API failures: a resort with missing data is shown as "no
  data" and excluded from the top 3; the run doesn't crash.
