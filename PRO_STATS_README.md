# PRO STATS — local MVP

Python 3.11+; standard library for local reports. Keep SDHQ_API_KEY in an environment variable, never in source or browser code. The repository is public: do not commit provider datasets, SQLite files or secrets.

1. Prepare an authorized provider CSV with id,name columns, using SDHQ IDs only.
2. Set SDHQ_API_KEY securely in your local environment.
3. Run python pro_stats_bootstrap.py --sport soccer --catalog players.csv --player 280555
4. Run python pro_stats_web.py --db sdhq.db
5. Open http://127.0.0.1:8080 on the same computer.

The bootstrap defaults to at most two player requests; check provider credit limits before expanding. Cached reports do not make API requests. Player search is limited to the imported catalog. Historical frequencies are descriptive, not calibrated probabilities.

Paper ledger functions are available in paper_tracker.py; the web UI displays the summary only.

Not ready for public deployment: authentication, HTTPS, persistent private storage, licensed odds feed, complete catalog ingestion, verified quarter aggregation, automated settlement and scheduling are outstanding. Do not expose the local HTTP server to the internet.
