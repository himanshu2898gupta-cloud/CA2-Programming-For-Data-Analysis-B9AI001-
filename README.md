# Automated DeFi Lending Risk & Liquidation Pipeline (Aave V3)

**Module:** B9AI001 – Programming for Data Analysis (Dublin Business School)  
**Author:** Himanshu Gupta  

## Overview
In DeFi lending protocols like Aave V3 on Ethereum Mainnet, users borrow stablecoins against crypto collateral without credit scores or KYC. If ETH drops sharply, borrowers whose Loan-to-Value (LTV) crosses the protocol threshold get liquidated by bots.

This project builds an automated data pipeline covering **500 real Aave V3 wallets** (381 active borrowers). It fetches and cross-checks live ETH prices, queries on-chain collateral and debt via Alchemy JSON-RPC, calculates LTV and behavioral risk profiles, saves snapshots and audit logs in SQLite/CSV, runs crash stress tests, and displays the results on a Streamlit dashboard (`app.py`).

## How the Pipeline Works
1. **Wallet Discovery (`src/ingestion/discover_wallets.py`):** Collects 500 unique Aave V3 wallet addresses from Blockscout REST API v2 into `data/wallets_500.csv`.
2. **Data Ingestion (`src/ingestion/prices.py`, `src/ingestion/alchemy_rpc.py`):** Fetches ETH prices from CoinGecko and DefiLlama, fetches Ethereum gas fees (Gwei), and queries each wallet's Aave V3 position (`getUserAccountData`) using `ThreadPoolExecutor`.
3. **Transformation & Testing (`src/transform/features.py`, `tests/test_features.py`):** Calculates `ltv_ratio`, assigns `risk_profile` tiers, and runs 10 unit tests covering boundary and edge cases.
4. **Orchestration & Storage (`pipeline.py`):** Writes the latest wallet state to `wallet_risk_analytics` (`replace`) and appends execution history to `pipeline_run_log` (`append`) in `automated_defi_risk.db`.
5. **Stress Testing (`src/transform/stress_test.py`):** Simulates -15%, -25%, and -35% ETH drops using `.copy()` DataFrames and saves results to `stress_test_simulation`.

## Key Metrics & Maths
- **Metrics tracked:** `ltv_ratio`, `health_factor` (`< 1.0` triggers liquidation), `gas_gwei` (higher gas reduces liquidator profit `Bonus - Gas Fee` and increases bad debt risk), `risk_profile` (4 behavioral tiers), `wallets_at_risk`, and `total_debt_at_risk_usd`.
- **Price Validation:** CoinGecko and DefiLlama prices are compared using `abs(cg - dl) / cg * 100`. If divergence is under `2.0%`, their average is used.
- **LTV & Edge Case:** `LTV = borrowed_usd / collateral_usd`. If collateral is `0` with positive debt, `calculate_ltv()` returns `float('inf')` instead of crashing with `ZeroDivisionError`.
- **Stress Test:** `shocked_price = base_price * (1 - drop_pct)`, then `shocked_ltv` is recalculated against `0.75`.
- **Lambda Functions:** In `pipeline.py` and `stress_test.py`, `df.apply(lambda row: ..., axis=1)` is used so `lambda row` unpacks the required columns from each row into `calculate_ltv()` and `assign_risk_profile()`.

## 500 Wallets, Rate Limits & Temporary Storage
- **Rate Limits:** CoinGecko allows 10–30 req/min (handled with `2^attempt` backoff on HTTP 429). DefiLlama allows ~300 req/min without an API key. Alchemy Free Tier caps `eth_getLogs` at 10 blocks and throughput at 330 CU/sec (`eth_call` = 26 CU). Running `max_workers=5` initially triggered 429 alerts (recovered via backoff), so we tuned it to `max_workers=3` for steady execution.
- **Temporary Storage:** Raw API JSON responses are not saved as temporary files; they are processed in memory and stored permanently in SQLite and CSVs (`wallet_risk_analytics.csv`, `stress_test_simulation.csv`, `pipeline_run_log.csv`). Only `data/wallets_500.csv` is kept as a reusable address list.

### Earlier 10-Wallet POC vs 500-Wallet Results
From `pipeline_run_log.csv`:
- **10-Wallet POC (`2026-11-25` & `2026-11-27`):** 10 wallets analyzed, 3 high-risk wallets detected (`ETH @ $1,686.83` and `$1,719.98`).
- **500-Wallet Run (`2026-12-09`):** 500 wallets analyzed, **36 high-risk wallets** (`ETH @ $1,471.89`, `0.59 Gwei`).
- **500-Wallet Stress Test (`stress_test_simulation.csv`):**
  - `-15%` drop ($1,251.11 ETH): `111` wallets at risk (`$171,809,392.94` debt)
  - `-25%` drop ($1,103.92 ETH): `163` wallets at risk (`$189,634,320.32` debt)
  - `-35%` drop ($956.73 ETH): `221` wallets at risk (`$398,841,119.84` debt)

## Deployment & Why There Is a Gap in Days
- **Automation & Hosting:** Automated on **GitHub Actions** (`.github/workflows/scheduler.yml`) to run unit tests and `pipeline.py` on push/PR and daily (`0 8 * * *`). The dashboard (`app.py`) is deployed on **Streamlit Community Cloud**.
- **Gap in Days & Timestamps:** GitHub Actions runs on temporary cloud VMs (`ubuntu-latest`), so scheduled runs log on GitHub Actions rather than writing back to the local `automated_defi_risk.db` / `pipeline_run_log.csv` (which only records manual local runs on Nov 25, Nov 27, and Dec 9). Also, GitHub's free-tier cron scheduler queues jobs during peak traffic, causing shifted run times or occasional skipped/batched days.

Live Dashboard: https://aave-v3-defi-risk.streamlit.app/

## AI-Assisted Functions Summary
- `src/ingestion/prices.py` (`fetch_with_retry`, `fetch_coingecko_price`, `fetch_defillama_price`, `get_validated_eth_price`): Retry logic and dual-oracle validation.
- `src/ingestion/alchemy_rpc.py` (`call_json_rpc`, `get_live_gas_price_gwei`, `get_aave_user_account_data`, `fetch_multiple_wallets_threaded`): JSON-RPC calls, hex ABI decoding, and threaded batching.
- `src/ingestion/discover_wallets.py` (`discover_aave_wallets`): Blockscout pagination for 500 addresses.
- `pipeline.py` & `src/transform/stress_test.py`: Pipeline orchestration, SQLite persistence, and crash simulation.
- `app.py`: Streamlit dashboard UI.

## AI Attribution
I came up with the project idea, overall architecture, data sources, and risk rules, and wrote the core transformation logic (`src/transform/features.py`) and unit tests (`tests/test_features.py`) myself. For the rest of the codebase—including API ingestion (`prices.py`, `alchemy_rpc.py`, `discover_wallets.py`, `aave_events.py`), multithreading integration, pipeline orchestration (`pipeline.py`), stress testing (`stress_test.py`), GitHub Actions setup (`.github/workflows/scheduler.yml`), the Streamlit app (`app.py`), and README structuring—I used Gemini/ChatGpt. All AI-assisted files are marked at the top with comments, and I have reviewed and tested the full pipeline myself.

AI Chat Log: [Gemini](https://gemini.google.com/app/09be894e97c1c385)