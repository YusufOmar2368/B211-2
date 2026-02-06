import pandas as pd
import numpy as np
CSV = "/Users/yomar/Downloads/players_stats_by_season_full_details.csv"

# thresholds (adjust if desired)
MIN_FGA = 50
MIN_3PA = 20
MIN_FTA = 20
MIN_GP = 10
MIN_MIN = 200

df = pd.read_csv(CSV)
# keep only regular season rows when present
if "Stage" in df.columns:
    df = df[df["Stage"].astype(str).str.contains("Regular", na=False)]

# normalize column names used below
cols = {c: c.strip() for c in df.columns}
df.rename(columns=cols, inplace=True)

# aggregate per Player+Season (handles duplicates/stages)
group_cols = ["Player", "Season"]
numeric = ["GP","MIN","FGM","FGA","3PM","3PA","FTM","FTA","PTS","BLK","STL"]
for c in numeric:
    if c not in df.columns:
        df[c] = 0
agg = df[group_cols + numeric].groupby(group_cols, as_index=False).sum()

# safe numeric conversion
for c in numeric:
    agg[c] = pd.to_numeric(agg[c], errors="coerce").fillna(0).astype(float)

# metrics
eps = 1e-12
agg["FG_pct"] = np.where(agg["FGA"]>0, agg["FGM"]/agg["FGA"], np.nan)
agg["3P_pct"] = np.where(agg["3PA"]>0, agg["3PM"]/agg["3PA"], np.nan)
agg["FT_pct"] = np.where(agg["FTA"]>0, agg["FTM"]/agg["FTA"], np.nan)
agg["PTS_per_min"] = np.where(agg["MIN"]>0, agg["PTS"]/agg["MIN"], np.nan)
agg["PTS_per_game"] = np.where(agg["GP"]>0, agg["PTS"]/agg["GP"], np.nan)
agg["Overall_shoot_pct"] = np.where((agg["FGA"]+agg["FTA"])>0,
                                    (agg["FGM"].fillna(0)+agg["FTM"].fillna(0)) /
                                    (agg["FGA"].fillna(0)+agg["FTA"].fillna(0)),
                                    np.nan)
agg["Blocks_per_game"] = np.where(agg["GP"]>0, agg["BLK"]/agg["GP"], np.nan)
agg["Steals_per_game"] = np.where(agg["GP"]>0, agg["STL"]/agg["GP"], np.nan)

# save full metrics
agg.to_csv("/Users/yomar/Downloads/player_season_metrics_full.csv", index=False)

# helper to build top-100 (optionally filtered)
def top_n(dfm, metric, n=100, filters=None):
    tmp = dfm.copy()
    if filters:
        for k,v in filters.items():
            tmp = tmp[tmp[k].fillna(0) >= v]
    return tmp[["Player","Season",metric]].dropna(subset=[metric]).sort_values(metric, ascending=False).head(n)

# produce and save top-100 lists (filtered by sensible minimums)
tops = {
    "FG_pct": {"filters":{"FGA": MIN_FGA}},
    "3P_pct": {"filters":{"3PA": MIN_3PA}},
    "FT_pct": {"filters":{"FTA": MIN_FTA}},
    "PTS_per_game": {"filters":{"GP": MIN_GP}},
    "PTS_per_min": {"filters":{"MIN": MIN_MIN}},
    "Overall_shoot_pct": {"filters":{"FGA": MIN_FGA, "FTA": MIN_FTA}},
    "Blocks_per_game": {"filters":{"GP": MIN_GP}},
    "Steals_per_game": {"filters":{"GP": MIN_GP}},
}

for metric, cfg in tops.items():
    table = top_n(agg, metric, 100, cfg.get("filters"))
    path = f"/Users/yomar/Downloads/top100_{metric}.csv"
    table.to_csv(path, index=False)

# print short preview
for metric in tops.keys():
    print(f"Top 5 by {metric}:")
    print(top_n(agg, metric, 5, tops[metric]["filters"]).to_string(index=False))
    print()
