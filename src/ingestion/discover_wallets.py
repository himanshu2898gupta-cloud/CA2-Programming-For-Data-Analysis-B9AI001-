#Generated with Gemini#
import os
import time
import requests
import pandas as pd

AAVE_V3_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
BLOCKSCOUT_URL = f"https://eth.blockscout.com/api/v2/addresses/{AAVE_V3_POOL}/transactions"

def discover_aave_wallets(target_count: int = 500)-> list:
    unique_wallets = set()
    params = {}
    page = 1

    print(f"Scanning Blockscout for {target_count} unique Aave V3 wallets")
    while len(unique_wallets) < target_count:
        resp = requests.get(BLOCKSCOUT_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        items = data.get("items", [])
        if not items:
            break

        for tx in items:
            sender = tx.get("from", {}).get("hash")
            if sender:
                unique_wallets.add(sender.lower())
            if len(unique_wallets) >= target_count:
                break
        print(f"Page {page}: Collected {len(unique_wallets)}/{target_count} unique wallets")

        next_params = data.get("next_page_params")
        if not next_params:
            break

        params = next_params
        page += 1
        time.sleep(0.2)

    return list(unique_wallets)[:target_count]

if __name__ == "__main__":
    wallets = discover_aave_wallets(500)
    os.makedirs("data", exist_ok=True)
    df = pd.DataFrame({"wallet": wallets})
    df.to_csv("data/wallets_500.csv", index=False)
    print(f"\nSaved {len(df)} unique wallets to data/wallets_500.csv")
