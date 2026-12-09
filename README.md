# CyberTrace

AI-driven social media analytics and cybersecurity intelligence framework with blockchain-based evidence integrity
(Telegram edition). Built from the project synopsis (BCY586).

Pipeline: Telegram API (Telethon) -> collection and storage (PostgreSQL / SQLite) -> analysis modules -> blockchain evidence layer -> dashboard.
Architecture diagram: docs/architecture.png. Screenshot checklist for your report: docs/SCREENSHOTS.md.

## Install once (Windows)
1. Python 3.12 (not 3.14, some packages have no Windows build for it yet) from python.org, tick "Add python.exe to PATH". Node.js LTS from nodejs.org.
2. Double-click **setup.bat** (needs internet). Say `y` to the AI models question for the best results.
   If setup fails with a build error, delete backend\.venv, install Python 3.12, and run setup.bat again.
   If npm complains about a missing D:\npm-cache folder, run: `npm config set cache "%LOCALAPPDATA%\npm-cache"`

## Run
Double-click **start.bat**. It starts the local blockchain, deploys the contract, starts the backend (port **8765**), starts the frontend, and opens http://localhost:5173.
The first start downloads the AI models in the background. The app opens immediately and upgrades itself when they are ready.

### Run each part by hand (what start.bat does)
Open a separate Command Prompt for each, inside the cybertrace folder:

| Part | Commands |
|---|---|
| Blockchain | `cd contracts` then `npx hardhat node` (leave open) |
| Deploy contract | new window: `cd contracts` then `npm run deploy` |
| Backend | `cd backend` then `.venv\Scripts\activate` then `uvicorn app.main:app --port 8765` |
| Frontend | `cd frontend` then `npm run dev`, open http://localhost:5173 |

Other commands: `npm run build` in frontend (then the backend also serves the app at http://localhost:8765),
`npm test` in contracts (the blockchain contract tests).

## Use it
- **Telegram page**: save api_id / api_hash from https://my.telegram.org, log in with the code Telegram sends, enter channel usernames (comma separated), Collect.
  Auto-refresh re-collects every 60 s. Turn on **Alert notifications** to get new high alerts in your Telegram Saved Messages.
- There is no sample data: the app shows only the live Telegram chats you analyze.
- **Threats** page: "Add to evidence chain" hashes a post (SHA-256) and stores the hash on the blockchain.
- **Evidence** page: re-verifies everything. "Tamper test" edits a stored record to show detection; "Restore" undoes it.
  "Re-anchor" appears after the Hardhat node was restarted (see Notes).
- **Accuracy check** page: precision, recall, F1 for threat flags, sentiment accuracy, and detection of planted behaviours.
- **Overview** page: export alerts, flagged posts and evidence as CSV, or open a printable report and save it as PDF.

## What is implemented (synopsis -> code)
| Synopsis module | Code |
|---|---|
| Telegram API (Telethon), replies, hashtags, mentions, timestamps | backend/app/telegram.py |
| Clean, de-duplicate, store in PostgreSQL | backend/app/db.py, service.py (SQLite by default, PostgreSQL via DATABASE_URL) |
| Labelled accuracy benchmark (48 hand-written test posts, never shown as data) | backend/data/eval_set.json |
| Sentiment and emotion (Hugging Face), sarcasm, Hindi and other languages | backend/app/nlp.py (4 models, background loading, keyword fallback) |
| Hashtag spikes, TF-IDF + K-Means topic groups | analytics.py |
| Graph, PageRank, centrality, community detection | analytics.py (NetworkX) |
| Suspicious URLs, coordinated posting, bot-like behaviour, impersonation | threats.py |
| SHA-256 evidence hashes in a Solidity contract on Hardhat | contracts/, backend/app/chain.py |
| Accuracy check (precision / recall / F1) | evaluation.py |
| CSV and printable report export | export.py |
| Alerts to Telegram Saved Messages | service.py notify_new_alerts, telegram.py send_to_me |
| Dashboard with alerts | frontend (React, TypeScript, Tailwind CSS, Recharts, Cytoscape.js) |

Audience statistics are aggregate only (language, posting hours, interest topics). No individual is profiled and no age or gender is guessed.
Scores are heuristic indicators for analyst review, not proof. Use public data only and follow Telegram's API terms and India's DPDP Act, 2023.

## PostgreSQL (optional)
Install PostgreSQL, run `createdb cybertrace`, then in backend/.env set
`DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/cybertrace`. Restart start.bat. SQLite is used otherwise.

## Notes
- Blockchain memory: the Hardhat node keeps its chain in memory, so a restart wipes it. The backend automatically replays the original recorded hashes onto the new contract (same order), so your evidence stays verifiable and anything changed since then still shows TAMPERED. The Evidence page tells you when this happened.
- Re-anchor (Evidence page) is only for rare cases, for example evidence stored while Hardhat was not running. It hashes the evidence as it is stored now, so use it only if you know it was not changed.
- If Hardhat is not running, the app falls back to a database hash chain automatically (shown on the Evidence page).
- Emotion and sarcasm models are English-only. Hindi and other non-Latin-script posts get sentiment from a multilingual model. Latin-script Hinglish is treated as English.
- The accuracy set is small (48 posts) and was written while building the rules, so the threat numbers are optimistic.
- Never share backend/data/telegram_session.session or telegram_config.json. They are your private Telegram login.

---

# More details (added later; nothing above was changed)

## All languages
CyberTrace analyses posts in any language, not only English or Hinglish.
- **Detection** (backend/app/lang.py): every post gets a language label. Non-Latin scripts (Hindi, Kannada, Tamil, Telugu, Arabic/Urdu/Persian, Chinese, Japanese, Korean, Russian/Cyrillic, Thai, Bengali, Greek, Hebrew and more) are recognised by script. Latin-script languages (English, Spanish, French, German, Portuguese, Italian, Indonesian/Malay, Turkish, Dutch, Hinglish) are recognised by common words. Anything else is labelled "Other" and treated like English.
- **Sentiment**: with the AI models installed, English posts use the English model and every other language uses the multilingual model (this now also covers Latin-script languages such as Spanish, French and Hinglish; this supersedes the older note below that said Hinglish is treated as English). Without the AI models, a small multilingual keyword list is used as a fallback (engine name "lexicon-multilingual").
- **Threat rules**: urgency, credential-request and scam wording are also checked in other languages. URL checks (look-alike domains, raw IP, no HTTPS, shorteners) work in any language.
- **Audience page**: a "Detected languages" card shows the per-language counts.
- Limits: emotion and sarcasm models are English-only. Language detection on very short posts (a few words, emoji only) is a guess. Keyword fallbacks are small, so install the AI models for real accuracy.

## Date and channel filters
A filter bar sits above every analysis page (Overview, Feed, Sentiment, Trends, Audience, Network, Threats). Choose a date range (1, 3, 7, 30 days or all time) and/or tick channels or accounts. All charts, alerts, the CSV files and the printable report follow the filter. The date range is counted back from the newest post in the dataset, so it also works for old or sample data. "Clear filters" resets everything.

## Automatic (scheduled) collection
Telegram page, card "Automatic collection": enter channels, an interval (5 to 1440 minutes) and messages per chat (10 to 500), then Turn ON. The backend collects by itself while it is running, even if the browser page is closed, shows last/next run and any error, and sends new high alerts to Saved Messages if that is switched on. It stops when you close the backend window. The 5-minute minimum protects your Telegram account from rate limits (FloodWait).

## Optional dashboard password
By default there is no login (the app is for your own PC). If you will expose it to others, add this line to backend/.env and restart:
`DASHBOARD_PASSWORD=choose-a-long-password`
The dashboard then shows a login screen and the API refuses requests without the login token. This is basic protection for a demo on a shared network, not a replacement for HTTPS and proper user accounts.

## Telegram step by step (api_id, api_hash, login, live test)
1. Open https://my.telegram.org in a browser and log in with your phone number (Telegram sends a code to your Telegram app).
2. Click "API development tools", fill the form (App title and Short name can be anything such as CyberTrace and cybertrace; platform Desktop), and Create application. Copy api_id (a number) and api_hash (32 characters).
3. In CyberTrace open the Telegram page, paste both, Save. They are stored only in backend/data/telegram_config.json on your PC.
4. Step 2 on that page: enter your phone number with country code, press Send code, enter the code (and your two-step password if you have one). The login is saved in backend/data/telegram_session.session.
5. Enter public channel usernames (for example `durov, telegram`) and press Collect. Switch to "Live data" (top right) and open Overview, Threats, Network.
6. Use only public channels you are allowed to analyse. Posts in groups show anonymous sender codes, never names.
Telegram's terms ask you not to flood the API. If you see a FloodWait error, wait the stated time. Logging out on the Telegram page deletes the saved session.

## Safety and GitHub: what NOT to upload
Never upload or share:
- backend/data/telegram_session.session and backend/data/telegram_config.json (these give access to your Telegram account and contain your api_hash)
- backend/.env (may hold your database password or dashboard password)
- backend/data/cybertrace.db (collected messages), backend/.venv, frontend/node_modules, contracts/node_modules, contracts/artifacts, contracts/cache, contracts/deployment.json, any __pycache__ folders
The included .gitignore already excludes these. Before pushing, run `git status` and check none of them is listed. If you ever pushed a session file by mistake, end that session in Telegram (Settings, Devices, terminate it), log out in the app, delete the file, and remove it from the repository history (or delete and recreate the repository).
After you log out in the app and delete those files you can publish the project on GitHub safely.

## Tests
The backend unit tests use made-up posts and fake API replies, so they are not included in this live-only package.

## What is deliberately not included
- Automatically opening suspicious links or analysing images: this could expose your PC or IP address to malware and phishing pages. Links are only checked by their text (domain rules).
- Training a new classifier: the labelled set is only 48 posts, too small for honest training. The rules and pretrained models are used, and the Accuracy check page shows how they do.

## Measure accuracy on your own data (label_tool.py)
`python label_tool.py export telegram 200` (in backend, venv active) writes data/to_label.csv from your collected live posts. Fill the `threat` column with 1 or 0 and the `sentiment` column with positive, neutral or negative (blank rows are skipped), save as data/labelled.csv, then run `python label_tool.py evaluate`. You get precision, recall, F1 and sentiment accuracy on real posts, which is the honest number to put in your report. A viva and demo outline is in docs/DEMO_SCRIPT.md.

## Troubleshooting
| Problem | Fix |
|---|---|
| "Backend not reachable" | Backend window closed or still starting; wait, or run the backend by hand (see Run). Port 8765 blocked: choose another port in start.bat and frontend/vite.config.ts. |
| Model download is slow or fails | The app still works with keywords; re-run later. Needs about 1 to 3 GB and internet. |
| FloodWait error from Telegram | Wait the stated seconds; use a longer schedule interval. |
| Evidence shows UNVERIFIABLE after restarting Hardhat | Expected; the app replays hashes automatically, or use Re-anchor if you know the data is unchanged. |
| Login screen appears unexpectedly | DASHBOARD_PASSWORD is set in backend/.env; remove it and restart. |
| Antivirus flags the session file | It is just your Telegram login; never share it. |

## Pick a chat instead of typing names (Your Telegram chats)
After you log in, the Telegram page automatically lists **all chats of your account**: channels, groups, contacts and bots, with tabs, a search box and the number of messages to read (50 to 500). Press **Analyze** next to a chat: CyberTrace collects it, runs all analysis and opens the Overview for that chat only. Use the filter bar (channel picker, "Clear filters") to compare it with others you analysed earlier. Typing channel usernames by hand still works (the "type channel usernames yourself" card).
Privacy: this reads only chats of the account you logged in with, on your own PC. Senders in groups and personal chats are stored as anonymous codes (user_xxxxxx), contact names appear only as the chat title on your own screen. Analyse only chats where you have the right to do so (do not analyse other people's private conversations without consent; DPDP Act 2023). Very large accounts (hundreds of chats) may take a few seconds to list; "Refresh list" reloads it.

## Delete collected data
Telegram page, card "Delete collected live data": removes all live Telegram messages stored on your PC and clears the dashboard. Tick the box to also delete saved evidence records (they hold the post text). The blockchain keeps only anonymous SHA-256 hashes, which cannot be turned back into text. Your Telegram account is not touched. Turn scheduled collection OFF first, otherwise it collects again. To remove everything by hand, close the app and delete backend\data\cybertrace.db; delete telegram_session.session to remove the login.

## Extra safety features (Privacy & security page)
Open the **Privacy** page in the dashboard for status lights and settings.
1. **Encrypted Telegram login.** Add `SESSION_PASSPHRASE=your long phrase` to backend/.env (needs the `cryptography` package; setup.bat installs it), restart, then log out and log in to Telegram once more. The login is then stored as `data/telegram_session.enc`, encrypted with a key derived from your passphrase (scrypt + Fernet/AES), and the plain `.session` file is no longer used. Honest limit: the passphrase sits in your .env on the same PC, so this protects you if the data folder is copied or uploaded by mistake, not if someone controls your whole PC. Wrong or lost passphrase: delete `data/telegram_session.enc` and log in again.
2. **Auto-delete after N days.** Privacy page: collected Telegram messages older than N days (by the message's own date) are removed automatically. 0 = off.
3. **Local-only access.** By default the backend answers only requests from this computer (loopback addresses, with a Host-header check against DNS rebinding), and start.bat starts it on 127.0.0.1. To allow other computers set `ALLOW_REMOTE=1` and also set `DASHBOARD_PASSWORD`.
4. **Hide message text.** A switch on the Privacy page replaces all message text with `[hidden · N chars]` on screen, in the CSV files and in the printable report. Scores, reasons, accounts and counts stay visible, so you can demo or screenshot without exposing messages. The evidence hashes are unaffected.
5. **Activity log.** Records logins and failed logins, Telegram login/logout, which chats were collected, scheduled runs, exports, evidence hashing, deletions, blocked connections and settings changes (last 1000 entries, never message text). "Clear log" erases it. The log lists chat names, so clear it before sharing your data folder.

## Open CyberTrace like a normal app (no commands)
After `setup.bat` has finished once:
1. Double-click **CyberTrace.vbs**. A small "Starting…" window appears; CyberTrace then opens in its own app window (Microsoft Edge or Chrome in app mode, no address bar). The first start also builds the dashboard (about a minute); later starts take a few seconds. The backend and the local blockchain run hidden in the background.
2. Double-click **Create Desktop Shortcut.vbs** once to put a CyberTrace icon on your Desktop; start it from there afterwards.
3. **Closing the CyberTrace window stops everything.** Technical details are written to backend\data\launcher.log.
`start.bat` still works as before (developer mode with three windows). If the app window does not open, install Edge or Chrome, or open http://127.0.0.1:8765 yourself while the small "CyberTrace is running" window stays open. If you edit the frontend code, the next start rebuilds it automatically.
A single installer .exe (PyInstaller) is not included: with scikit-learn, the AI models and Hardhat it is large and fragile, and I cannot build or test Windows executables here. This launcher gives the same double-click experience using your installed Python and Node.


---

# Version 2: live-only data, Analyze report and new look

- **No sample data.** The simulated dataset is gone from the app. A fresh start shows an empty state until you analyze a real chat. Older databases are cleaned automatically on first start (simulated posts and evidence made from them are removed). The 48-post labelled set (backend/data/eval_set.json) remains only as the accuracy benchmark on the Accuracy page; the unit tests use their own fixture in backend/tests/fixtures.
- **Home page.** Opening the app shows the welcome screen. After you log in to Telegram it lists all your channels, groups, contacts and bots. Press **Analyze** next to one.
- **Analyze runs in two real stages**, shown in a progress window: (1) reading the messages and analysing language, sentiment and emotion, (2) scanning for scam links, bots, coordination and impersonation and building the network. Then the **Report** page opens.
- **Report page.** Overall risk score (0 to 100) on a gauge with a Low/Moderate/High/Critical verdict, plain-language findings, key numbers, the top flagged messages with the reasons and a "Seal as evidence" button, most active accounts, mood, emotions, languages, shared links, and shortcuts to the detailed pages. The score formula is printed under the gauge; it is an indicator, not proof. "Recently analyzed" on Home reopens earlier chats.
- **New look.** Dark cyber theme, animated radar logo, glass cards, grouped sidebar, animated counters. The design is only styling: all earlier features (filters, scheduling, privacy page, evidence, exports) work as before.
- **Filter bar** now lists chats by name (not individual sender codes), so you can compare chats you analysed earlier.

Design previews (rendered with test data, not real Telegram data) are in docs/preview.

## v3 · Telegram and X, each as its own live app

When CyberTrace opens, you first see a chooser: **Telegram Live** or **X Live**. Each one opens its own full workspace (Home, Report, Overview, Feed, Sentiment, Trends, Audience, Network, Threats, Evidence, Accuracy, setup, Privacy) with its **own live data, reports and evidence**. Nothing is mixed. Use the Telegram | X switch at the top of the sidebar, or "All platforms" to return to the chooser. Telegram is blue, X is monochrome.

### Using X
1. Sidebar → **X connection**. Follow the 4 steps to get a **Bearer Token** from developer.x.com and paste it. It is stored only on this PC. (Or set the `X_BEARER_TOKEN` environment variable.)
2. **Home** → type an `@account`, a `#hashtag` or keywords (several allowed, comma-separated) → **Analyze**. You get the same detailed Report as Telegram.

### Honest notes about X
- X's API access and any charges are managed in your own X developer account; check it for current terms.
- CyberTrace puts **no limit** on posts or history: choose "All" in the posts dropdown. Searches first try X's full-history endpoint; if your X plan does not include it, CyberTrace falls back to the last 7 days and tells you.
- Scheduled collection has no minimum interval or post cap from CyberTrace. X and Telegram still apply their own rate limits.
- **Live only:** this package contains no simulated posts, no sample data and no fake API responses. The only built-in data is a small hand-labelled set of example sentences (`backend/data/eval_set.json`) used by the Accuracy page to score the detectors. **Not tested by me:** real calls to X or Telegram, because that needs your accounts. If X changes a field, tell me the error text and it can be fixed quickly.
- New routes: `/api/telegram/...` and `/api/x/...` (the dashboard picks them automatically).

### Also added
- **History** page (each platform): every stored past analysis with totals, open its report, or remove just that one.
- **X alerts:** new high alerts from X analyses can be sent to your own Telegram Saved Messages (turn on under X connection; Telegram must be logged in).
- **Combined report:** one printable page with a Telegram section and an X section (button on the first screen).
- New routes: `/api/{telegram|x}/notify`, `/api/{telegram|x}/data/delete_chat`, `/api/combined/report`.
