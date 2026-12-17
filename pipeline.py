#Generated with Gemini#
import sqlite3
import pandas as pd
from datetime import datetime, timezone

from src.ingestion.prices import get_validated_eth_price
from src.ingestion.alchemy_rpc import get_live_gas_price_gwei, fetch_multiple_wallets_threaded
from src.transform.features import calculate_ltv, assign_risk_profile

def run_defi_risk_pipeline():
    print ("-" * 60)
    print ("Started Automated DEFI Lending Risk Pipeline (AAVE V3)")
    print ("-" * 60)

    print ("\n[Step 1] Ingesting Live Market Prices & Gas Fees.")
    eth_price = get_validated_eth_price()
    gas_gwei = get_live_gas_price_gwei()
    print (f"Verified Live ETH Price: ${eth_price:,.2f}")
    print (f"Live Ethereum Gas Price: {gas_gwei:.2f} Gwei")

    print ("\n[Step 2] Processing Real on-chain Aave V3 Borrower Wallets.")

    wallets_df = pd.read_csv("data/wallets_500.csv")
    wallet_list = wallets_df["wallet"].tolist()

    onchain_data = fetch_multiple_wallets_threaded(wallet_list, max_workers=3)
    df = pd.DataFrame(onchain_data)
    df['borrowed_usd'] = df['total_debt_usd']
    df['eth_collateral'] = df['total_collateral_usd'] / eth_price
    df['tx_count'] = 50
    df['is_liquidated'] = (df['health_factor'] < 1.0).astype(int)
    df['ltv_ratio'] = df.apply(lambda row: calculate_ltv(row['borrowed_usd'], row['total_collateral_usd']), axis=1)    


    print ("\n[Step 3] Applying Behavorial Risk Rule Engine.")
    df['risk_profile'] = df.apply(lambda row: assign_risk_profile(row['total_collateral_usd'], row['tx_count'], row['ltv_ratio']), axis=1)
    df['gas_gwei'] = gas_gwei
    display_cols = ['wallet', 'total_collateral_usd', 'borrowed_usd', 'ltv_ratio', 'risk_profile', 'is_liquidated']
    print (f"-> Total Wallets Analyzed: {len(df)} | Active Borrowers (Debt > 0):{(df['borrowed_usd'] > 0).sum()}")
    print(df[display_cols].sort_values(by='borrowed_usd', ascending=False).head(10).to_string(index=False))      

    print ("\n[Step 4] Persisting Analytics & Run Audit to SQLite Database.")
    db_name = "automated_defi_risk.db"
    Conn = sqlite3.connect(db_name)
    df.to_sql('wallet_risk_analytics', Conn, if_exists='replace', index=False)

    run_log = pd.DataFrame([{
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "eth_price_usd": eth_price,
        "gas_price_gwei": gas_gwei,
        "wallets_analyzed": len(df),
        "high_risk_count": int((df['risk_profile'] == 'High Risk / Liquidation Candidate').sum())


    }])
    run_log.to_sql('pipeline_run_log', Conn, if_exists="append", index=False)
    Conn.close()

    print (f"Success! Data saved to 'wallet_risk_analytics' & 'pipeline_run_log' in {db_name}")
    print ("\n Pipeline Run Completed Successfully")

if __name__ == "__main__":
    run_defi_risk_pipeline() 






