# Proof Library

Proof Library helps the encoding team use the **right customer label proof** every time.
It keeps one master registry of approved proof PDFs and lets people:

- **Find a proof fast**: scan a UPC or search by customer, item, or label size, then open the verified PDF.
- **Spot outdated artwork**: proofs at or past their two-year anniversary are flagged "Renewal required".
- **Track customer approvals**: record the approval date and evidence, and follow up on missing items, renewals, and approvals in the Customer Control Center.
- **Bring in new proofs safely**: the app watches the proof folders, reads the PROOF INFO block in new PDFs, recognises new versions of an existing proof, and an administrator confirms and publishes them.

It runs on Windows as a desktop app, and one PC can also act as a **shared browser host** so other
encoding-room PCs can search proofs in Edge or Chrome without installing anything.

> Current version: **V2.22.0** (automatic new-version matching, duplicate cleanup, and the PROOF INFO
> block). The version shows in the launcher title, every window title, and every browser page header.
> V2.21 and V2.22 have passed the automated tests but still need testing on the real Windows host and a
> second encoding-room PC before department rollout.

## Which guide do I need?

| I want to... | Read |
| --- | --- |
| Install it, set up the shared host, connect other PCs, upgrade | [docs/SETUP_AND_HOSTING.md](docs/SETUP_AND_HOSTING.md) |
| Look up proofs, publish new proofs, handle renewals and approvals | [docs/DAILY_WORKFLOW.md](docs/DAILY_WORKFLOW.md) |
| Prepare proof artwork so the app can read it (artwork team) | [docs/PROOF_INFO_BLOCK.md](docs/PROOF_INFO_BLOCK.md) |
| Change the code, understand the files, run the tests, cut a release | [docs/DEVELOPER.md](docs/DEVELOPER.md) |
| See what changed in each release | `WHAT_IS_NEW_V2_22.txt`, `WHAT_IS_NEW_V2_21.txt`, `WHAT_IS_NEW_V2_20.txt`, and older `*.txt` notes |

## Quick start (one PC)

1. Install **Python 3.10 or newer for Windows**, with the default "tcl/tk" option ticked. Nothing else is
   needed: the app's libraries (openpyxl, pypdf) are bundled in `app\_vendor`.
2. Copy this whole folder to a local folder on the PC, for example `C:\ProofLibrary`.
3. Double-click **`Launch_Proof_Library.bat`**.
4. In the launcher, open **Setup & access > Check / change shared registry source** and confirm it points at
   the live registry (normally `Z:\Proofs\_Proof_Registry\Proof_Registry.xlsx`).
5. Click **Open QA lookup** to search proofs, or **Open management** to review and publish new proofs.

Want to try it without touching live data? Open **Verification & support > Offline sample**, which uses the
bundled sample registry (`app\Proof_Registry_Optimized.xlsx`, 808 proofs) read-only.

## The launcher at a glance

| Launcher button | What it does |
| --- | --- |
| **QA Proof Search** (Open QA lookup) | Read-only search. Shows reviewed proofs only and opens the verified PDF. |
| **Proof Management** (Open management) | Everything in QA plus the New Proofs monitor, publishing, and replacing old versions. |
| **Start shared browser host** | Serves proof search to other PCs over the room network, optionally with password-protected browser management. |
| **Customer control center** | Renewals, missing items, approval checks, and follow-up tracking. |
| **Setup & access** | Room network access, hosted access mode (QA or QA + Management), registry source, and restoring the bundled registry. |
| **Verification & support** | Live registry check, full PDF link check, full release checks (tests), offline sample, coverage report, desktop shortcut. |

## Ground rules

These are deliberate and the app enforces most of them:

- **The master workbook is the source of truth.** Never use *Restore bundled registry* on a working install;
  it replaces the live registry with the 808-proof sample.
- **Only one PC publishes.** Run one management window or one shared host with management at a time.
- **Nothing is deleted.** Replaced proofs go to `_Superseded_Proofs`, duplicate copies go to `_Cleanup`,
  and every workbook change makes a timestamped backup first.
- **No automatic publishing.** A person confirms the customer approval date and evidence before any proof
  goes live.
- **Badges are advice, not a release gate.** The app does not block production orders; staff still check
  the artwork and the approval.
- **Private network only.** The browser host is for the encoding-room network. Never expose it to the
  internet; remote management requires HTTPS.

## Where things live

```
Z:\Proofs\                              proof root (configurable)
  <Customer>\                           one folder per customer; new PDFs go here
  _Proof_Registry\Proof_Registry.xlsx   live master registry
  _Proof_Registry\Proof_Registry_Customer_Control.json   follow-up tracker
  _Superseded_Proofs\                   archived old versions (after Replace)
  _Cleanup\<date_time>\                 duplicate copies moved by V2.21, with cleanup_log.csv

<install folder>\
  Launch_Proof_Library.bat              start here
  Host_Configuration.json               this PC's host settings (keep it on upgrade)
  Active_Items_Import_Template.csv      template for importing the active item list
  app\                                  the application
```

Folders whose names start with `_` are never scanned for new proofs.

## Support checklist

If something looks wrong, in this order:

1. **Verification & support > Live registry check**: confirms the workbook loads and shows the proof counts.
2. **Verification & support > Full PDF link check**: confirms every registered PDF exists and matches its stored hash.
3. Browser clients: open `http://<host>:8765/health` from the client PC. See *Troubleshooting* in
   [docs/SETUP_AND_HOSTING.md](docs/SETUP_AND_HOSTING.md#troubleshooting).
4. The launcher shows task output at the bottom of its window, and saves logs to
   `%LOCALAPPDATA%\Proof_Library\Launcher\`.
5. To see which version ran on a PC and when, open `%LOCALAPPDATA%\Proof_Library\Version_History.csv`
   (one line per launcher or host start).
