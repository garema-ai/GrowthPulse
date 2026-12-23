# GrowthPulse | E-commerce Growth & Retention Intelligence
Independent portfolio project by Garema Dogra. Fictional beauty ecommerce business with completely synthetic 2025 data; not affiliated with Purplle. No internal or real customer data.

## Run in the browser
1. Extract the project ZIP. Create a public GitHub repository named `GrowthPulse`.
2. Upload the files directly to the root of the repository (app.py, analytics.py, sessions.csv, requirements.txt, generate_data.py, README.md, GrowthPulse_Analysis.ipynb).
3. Visit https://share.streamlit.io/ and deploy from GitHub. Branch `main`, entrypoint `app.py`.
4. Test all six pages before sharing your live link. The source has been syntax checked and analytics tested; live Streamlit deployment is not verified.

## Analysis workflow
Open `GrowthPulse_Analysis.ipynb` in Google Colab. Run the setup cell and upload the original ZIP. Execute the remaining cells in order. The SQLite query shows SQL-based regional diagnostics. Python calculates funnels, acquisition economics, retention cohorts, 90-day value, RFM, A/B tests and market playbooks.

## Data dictionary
One row per session. `session_id` is unique; `customer_id` links repeat sessions. `date` is the calendar date, `city` is the fixed customer market, `channel` is session channel, `category` is intended product category, `first_session` identifies first observed session, `arm` identifies randomized experiment assignment or Not enrolled. `in_stock`, `view`, `cart`, `checkout`, `purchase` are booleans. `revenue`, `variable_cost`, `media_cost` are simulated INR amounts. A purchase is at most one per session. Recreate via `python generate_data.py` with fixed seed.

## KPI definitions and caveats
- Conversion is purchase sessions / sessions; stage rates use preceding stage. First observed buyers are not verified lifetime-new customers.
- Paid media CAC proxy is total channel media spend / first-touch observed buyers. Session ROAS uses session-channel revenue / media spend. Neither is incremental nor a fully attributed metric. Organic cost not modeled.
- Cohorts use first observed purchase month; M0 includes the first purchase, later months show repeat purchase activity, future periods are blank.
- 90-day observed contribution value uses days 0–89 for mature buyers only; excludes media cost and is not projected lifetime value. RFM is rule-based.
- Experiment: one randomly assigned first session per eligible customer June–October. Primary purchase conversion is intent-to-treat. Two-sided pooled proportion z test, unpooled Wald CI, exact binomial sample-ratio check, secondary contribution Welch test. No real-world causal claim.
- Regional playbooks are proposed hypotheses. Scenario fixes traffic, downstream rates, order value and supply; it is illustrative, not a forecast.
