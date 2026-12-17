# AI-Assisted Module: Streamlit dashboard scaffolded with Gemini / Antigravity AI
# Purpose: Interactive web UI to visualize 500-wallet risk analytics, stress test results, and audit logs.

import streamlit as st
import pandas as pd

st.set_page_config(page_title="Aave V3 DeFi Risk Dashboard", layout="wide")
st.title("Aave V3 DeFi Lending Risk & Stress Test Dashboard")
st.caption("B9AI001 – Automated On-Chain Risk Pipeline (500 Ethereum Mainnet Wallets)")

# Load exported CSV datasets generated from SQLite (automated_defi_risk.db)
wallets_df = pd.read_csv("wallet_risk_analytics.csv")
stress_df = pd.read_csv("stress_test_simulation.csv")
logs_df = pd.read_csv("pipeline_run_log.csv")

latest_log = logs_df.iloc[-1]
active_borrowers = int((wallets_df["borrowed_usd"] > 0).sum())

# Top-level KPI metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Verified ETH Price", f"${latest_log['eth_price_usd']:,.2f}")
col2.metric("Live Gas Price", f"{latest_log['gas_price_gwei']:.2f} Gwei")
col3.metric("Wallets Analyzed", int(latest_log['wallets_analyzed']), delta=f"{active_borrowers} Active Borrowers")
col4.metric("High Risk Wallets (LTV > 0.75)", int(latest_log['high_risk_count']))

st.divider()

# Section 1: Stress Test Results with formatted currency and axis labels
st.subheader("1. Macroeconomic Price Shock Stress Test (-15%, -25%, -35% ETH Crash)")
stress_display = stress_df[["scenario", "eth_price_shocked", "drop_percent", "wallets_at_risk", "total_debt_at_risk_usd"]].rename(columns={
    "scenario": "Crash Scenario",
    "eth_price_shocked": "Shocked ETH Price ($)",
    "drop_percent": "Price Drop (%)",
    "wallets_at_risk": "Wallets at Risk",
    "total_debt_at_risk_usd": "Total Debt at Risk ($)"
})
stress_display["Shocked ETH Price ($)"] = stress_display["Shocked ETH Price ($)"].apply(lambda x: f"${x:,.2f}")
stress_display["Total Debt at Risk ($)"] = stress_display["Total Debt at Risk ($)"].apply(lambda x: f"${x:,.2f}")

st.dataframe(stress_display, width="stretch", hide_index=True)
st.bar_chart(
    stress_df.set_index("drop_percent")["total_debt_at_risk_usd"],
    x_label="ETH Price Shock (%)",
    y_label="Systemic Debt at Risk (USD)"
)

# Section 2: Risk Profile Distribution & Interactive Wallet Table
st.subheader("2. 500-Wallet Behavioral Risk Breakdown")
st.bar_chart(
    wallets_df["risk_profile"].value_counts(),
    x_label="Behavioral Risk Profile",
    y_label="Number of Wallets"
)

selected_profile = st.selectbox("Filter Wallets by Risk Profile", ["All"] + list(wallets_df["risk_profile"].unique()))
filtered_df = wallets_df if selected_profile == "All" else wallets_df[wallets_df["risk_profile"] == selected_profile]
wallet_display = filtered_df[["wallet", "total_collateral_usd", "borrowed_usd", "ltv_ratio", "health_factor", "risk_profile"]].head(50).rename(columns={
    "wallet": "Wallet Address",
    "total_collateral_usd": "Collateral ($)",
    "borrowed_usd": "Borrowed Debt ($)",
    "ltv_ratio": "LTV Ratio",
    "health_factor": "Health Factor",
    "risk_profile": "Risk Profile"
})
wallet_display["Collateral ($)"] = wallet_display["Collateral ($)"].apply(lambda x: f"${x:,.2f}")
wallet_display["Borrowed Debt ($)"] = wallet_display["Borrowed Debt ($)"].apply(lambda x: f"${x:,.2f}")
wallet_display["LTV Ratio"] = wallet_display["LTV Ratio"].apply(lambda x: f"{x:.2%}")

st.dataframe(wallet_display, width="stretch", hide_index=True)

# Section 3: Historical Audit Log
st.subheader("3. Pipeline Execution Audit Log (10-Wallet POC -> 500-Wallet Scale)")
logs_display = logs_df.rename(columns={
    "run_timestamp": "Execution Timestamp (UTC)",
    "eth_price_usd": "ETH Price ($)",
    "gas_price_gwei": "Gas Price (Gwei)",
    "wallets_analyzed": "Wallets Analyzed",
    "high_risk_count": "High Risk Count"
})
st.dataframe(logs_display, width="stretch", hide_index=True)