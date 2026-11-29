# CeDInt floor 1 – Day-ahead energy forecasting: results summary

*CeDInt-SEF – DataPack Energy Forecaster · Tools for Big Data Analysis (UPM) · Group 3 · Backlog task T42 (F8.3)*

## 1. Objective

The team forecasts the hourly electricity use of floor 1 of CeDInt (UPM) one day ahead, issued at local midnight for the next 24 h, per zone (NE, NW, SE, SW) and load type, and for the floor-1 total, following CRISP-DM within Scrum (four sprints, 1 Oct – 25 Nov 2026).

## 2. Data and method

The data cover hourly records from Apr 2020 to Feb 2023 and, after a 902-day gap, minute records aggregated to hours for 18 Aug – 13 Oct 2025. The clean dataset (v0.4, 470,680 rows) flags problems instead of deleting them; 86 % of hours have a usable target. Models were trained on 1 Jun 2020 – 30 Jun 2022. For each of the 14 series, Chronos-Bolt, GBM, LightGBM, Random Forest, CatBoost and a Chronos + GBM hybrid were compared on 16 Oct – 31 Dec 2022, a window out-of-sample for every model; after a self-audit the GBM and hybrid were rebuilt without leaking inputs (audit notebooks 00–04). From this choice the team delivers one model, Chronos-Bolt, for all 14 series, scored once on two unseen tests: 1 Jan – 28 Feb 2023 and 18 Aug – 13 Oct 2025 (NE, NW, SE only). Headline measure: skill = 1 − RMSE(model) / RMSE(naive, same hour yesterday); ASHRAE Guideline 14 is a reference only.

## 3. Key results

| Series meeting the target (Chronos-Bolt; Lighting per day) | Validation | Test 2023 | Test 2025 |
|---|---|---|---|
| Constant loads (CV(RMSE) ≤ 15 %) | 4 of 4 | 4 of 4 | 2 of 3 |
| Plugs & Sockets (CV(RMSE) ≤ 30 %) | 2 of 4 | 2 of 4 | 2 of 3 |
| HVAC (30–50 %, \|NMBE\| ≤ 10 %, positive skill) | 0 of 3 | 2 of 3 | 2 of 3 |
| **Total (reference portfolio: 7 of 14 · 8 of 14 · 6 of 11)** | **6 of 14** | **8 of 14** | **6 of 11** |

- **Delivered model, Chronos-Bolt:** best on 10 of 14 series in the per-series portfolio (kept as reference) and less than 2 points behind the winner on the other 4 (hybrid for NE Plugs & Sockets and NW Lighting, CatBoost for NW Plugs & Sockets, Random Forest for NE HVAC, a tie). It uses only the past of each series (no sensor leakage, no weather feed) and is used zero-shot.
- **Skill:** Chronos-Bolt is positive in all 39 series-period combinations, with a median skill of 0.27 (validation), 0.30 (test 2023) and 0.25 (test 2025) (portfolio: also 39 of 39). Lighting stays hardest (hourly CV(RMSE) 72–341 % on validation) and is judged per day.
- **Floor-1 total:** summing the Chronos-Bolt forecasts needs no extra model; on the same hours it reaches 41.9 % on test 2023, against 41.5 % for the best LightGBM method (MinT) and 49.6 % for the seasonal naive (same hour last week); 2025 without SW: 28.2 % (naive 44.9 %).
- **Multi-day outlook (T37, separate GBM experiment):** still beats the seasonal naive at 7 days in 17 of 18 cases; NW HVAC 2023 error grows from 50 % (1 day) to 80 % (7 days); measured weather as a perfect forecast (upper bound).

## 4. What explains the errors, drivers and limits

*NMBE = (actual − forecast) / mean actual: positive = too low*

- **Meter faults, not the model:** NE HVAC test 2023: CV(RMSE) 691.6 % → 13.2 % without flagged hours (a diagnostic).
- **Level shifts in building use:** 8 series-period cases have \|NMBE\| above 10 %; a 7-day level update brings 6 within target (e.g. SE Plugs & Sockets 2023: +15.4 % → −0.7 %). Not fixed: NE HVAC 2023, SE Lighting 2025.
- **Leakage found and corrected:** the GBM's 24-hour rolling mean included the forecast hour, and same-hour indoor readings are unknown a day ahead (SHAP, T33, had ranked `roll_mean_24` first); fixing this raises the GBM's NW HVAC test 2023 error from 29.6 % to 49.5 %. The delivered Chronos-Bolt uses only past consumption; in the reference portfolio Random Forest and CatBoost were not retrained (NW Plugs & Sockets, CatBoost, still to check).

## 5. Value for the building manager and next steps

A Streamlit dashboard (T36) with seven views shows consumption, drivers, forecasts, the scorecard, the floor total and data quality, with actions and alerts. The product is a historical forecasting prototype, not yet a live nightly system; Chronos-Bolt has no weather or calendar inputs, so it reacts a day late to restarts and holidays; savings in euros are not quantified. Roadmap: now, automate day-ahead Chronos-Bolt; next, Chronos-2 with weather and calendar inputs and strict day-ahead Random Forest and CatBoost; then, rolling re-fit and real weather forecasts. DataPack v1.0: Moodle by 14 Dec 2026.


