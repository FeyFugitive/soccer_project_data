from app.pipeline.run_pipeline import run_full_pipeline


if __name__ == "__main__":
    matches_df, player_stats_df, player_features, team_features, injuries, ingest_meta = run_full_pipeline()

    print("\n=== PIPELINE DEMO OUTPUT ===")
    mode = ingest_meta.get("ingestion_mode", "?")
    src = ingest_meta.get("ingestion_source", "?")
    reason = ingest_meta.get("reason")
    print(f"Data source: {src}  |  mode: {mode}" + (f"  |  reason: {reason}" if reason else ""))
    print(f"Matches rows: {len(matches_df)}")
    print(f"Player stat rows: {len(player_stats_df)}")
    print(f"Player features: {len(player_features)}")
    print(f"Team features: {len(team_features)}")
    print(f"Injury records: {len(injuries)}")
    if mode == "fallback":
        print(
            "\nTip: For real internet data, set FOOTBALL_DATA_API_TOKEN (see README) "
            "or run on a network where FBref returns HTTP 200."
        )
