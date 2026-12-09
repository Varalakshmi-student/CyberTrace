# Demo and viva script (about 8 minutes)

**Before you start:** run start.bat, log in to Telegram once, collect 1 or 2 public channels. Everything shown is live data from your own account.

1. **Problem (30 s).** Telegram hosts scams, fake accounts and coordinated campaigns. Analysts need one tool that detects them and keeps tamper-proof evidence.
2. **Architecture (45 s).** Show docs/architecture.png: Telegram API -> store (SQLite/PostgreSQL) -> analysis -> blockchain hashes -> dashboard.
3. **Live collection (1 min).** Telegram page: collect a channel. Mention only public data, anonymous sender codes in groups.
4. **Overview (30 s).** KPIs, alerts, language and filter bar (date range + channel).
5. **Sentiment page (45 s).** Sentiment, emotions, sarcasm; works for many languages (Audience page shows detected languages). Say honestly: emotion and sarcasm models are English-only.
6. **Trends (45 s).** Hashtag spikes and TF-IDF + K-Means topic groups.
7. **Network (45 s).** Cytoscape graph, PageRank = node size, colours = communities, red ring = flagged accounts.
8. **Threats (1 min).** Open one high alert and read the reasons (look-alike URL, no HTTPS, urgency). Stress: transparent rules, no black box.
9. **Evidence (1.5 min).** Add a post to the evidence chain (SHA-256 -> Solidity contract on Hardhat). Press "Tamper test": status changes to TAMPERED. Press "Restore": verified again. Explain only the hash is on-chain, no personal data.
10. **Accuracy page (45 s).** Precision, recall, F1. Say plainly the labelled set is small; show label_tool.py as the way to measure on real data.
11. **Limits and ethics (30 s).** Scores are indicators, not proof; DPDP Act 2023; Telegram API terms; no profiling of individuals.

## Likely questions
- **Why blockchain?** Tamper-evidence: any later change to a stored post no longer matches its on-chain hash.
- **Is the Hardhat chain real?** It is a local test chain, enough to show the mechanism. For production use a public or permissioned chain.
- **How accurate is it?** Show the Accuracy page and explain the labelled set is small; real numbers come from label_tool.py.
- **Which languages?** Detected automatically (script and word based). Sentiment uses a multilingual model; emotion and sarcasm are English-only.
- **Why SQLite and PostgreSQL?** SQLite for easy setup, PostgreSQL via DATABASE_URL as in the synopsis.
- **Privacy?** Public data only, aggregate audience stats, anonymous sender codes, nothing personal on-chain.
