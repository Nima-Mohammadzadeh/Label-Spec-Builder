# Proof Library

Proof Library helps the encoding team use the **right customer label proof** every time.
It keeps one master registry of approved proof PDFs and lets people:

- **Find a proof fast**: scan a UPC or search by customer, item, or label size, then open the verified PDF.
- **Build new proofs**: lay out an RFID label in the Label Spec Builder, or fill the two-page
  Printing & Encoding Proof in the Proof Builder, with the EPC encoding breakdown worked out for you.
- **Hold proofs until the customer approves**: proofs sent from the Spec Builder wait in *Proofs on hold*,
  hidden from QA, and are published (replacing the old version) in one step once the approval date is entered.
- **Spot outdated artwork**: proofs at or past their two-year anniversary are flagged *Renewal required*.
- **Follow up on approvals**: the Customer Control Center tracks missing items, renewals, and approvals.
- **Pick up new PDFs safely**: the app watches the customer folders, reads the proof's form fields or PROOF INFO
  block, recognises new versions of an existing proof, and an administrator confirms and publishes them.

It runs on Windows as a desktop app. One PC can also run the **shared browser host**, so every
encoding-room PC can use the one-page workspace in Edge or Chrome without installing anything.

> Current version: **V2.27.0**. The version shows in the launcher title, every window title, and every browser
> page. Releases since V2.21 have passed the automated tests (184) but still need testing on the real Windows
> host and a second encoding-room PC before department rollout.

## Which guide do I need?

| I want to... | Read |
| --- | --- |
| Install it, set up the shared host, connect other PCs, upgrade | [docs/SETUP_AND_HOSTING.md](docs/SETUP_AND_HOSTING.md) |
| Look up proofs, build and publish proofs, handle renewals and approvals | [docs/DAILY_WORKFLOW.md](docs/DAILY_WORKFLOW.md) |
| Use the browser workspace and its tabs | [docs/ONE_PAGE_WORKSPACE.md](docs/ONE_PAGE_WORKSPACE.md) |
| Lay out a label and make its proof sheet | [docs/LABEL_SPEC_BUILDER.md](docs/LABEL_SPEC_BUILDER.md) |
| Send proofs to the library and publish them after approval | [docs/PROOFS_ON_HOLD.md](docs/PROOFS_ON_HOLD.md) |
| Use the two-page proof template or the desktop Proof Builder | [docs/PROOF_TEMPLATE.md](docs/PROOF_TEMPLATE.md) |
| Add a PROOF INFO text block to older-style artwork | [docs/PROOF_INFO_BLOCK.md](docs/PROOF_INFO_BLOCK.md) |
| Change the code, understand the files, run the tests, cut a release | [docs/DEVELOPER.md](docs/DEVELOPER.md) |
| See what changed in each release | `WHAT_IS_NEW_V2_27.txt`, and [docs/RELEASE_HISTORY.md](docs/RELEASE_HISTORY.md) for every earlier release |

## Quick start (one PC)

1. Install **Python 3.10 or newer for Windows**, with the default "tcl/tk" option ticked. Nothing else is
   needed: the app's libraries (openpyxl, pypdf) are bundled in `app\_vendor`.
2. Copy this whole folder to a local folder on the PC, for example `C:\ProofLibrary`.
3. Double-click **`Launch_Proof_Library.bat`**.
4. In the launcher, open **Setup & access > Check / change shared registry source** and confirm it points at
   the live registry (normally `Z:\Proofs\_Proof_Registry\Proof_Registry.xlsx`).
5. Click **Start everything**. It tidies up files this version no longer needs (it asks first and moves them to
   `_Archive`, never deletes), starts the shared host if it isn't already running, and opens the one-page workspace.
6. Optional: **Verification & support > Create desktop shortcut**. The shortcut does *Start everything* directly.

Want to try it without touching live data? Open **Verification & support > Offline sample**, which uses the
bundled sample registry (`app\Proof_Registry_Optimized.xlsx`, 808 proofs) read-only.

## The launcher at a glance

| Launcher button | What it does |
| --- | --- |
| **Start everything** | The one button for every day: tidies up old files (asks first), starts the shared host if it isn't running, and opens the workspace. `Launch_Proof_Library.bat --start` and the desktop shortcut do the same. |
| **QA Proof Search** | Read-only desktop search. Shows reviewed proofs only and opens the verified PDF. |
| **Proof Management** | Everything in QA plus the Proof Monitor: new PDFs, proofs on hold, publishing, replacing old versions. |
| **Start shared browser host only** | Serves the one-page workspace to other PCs over the room network, optionally with password-protected management. |
| **Open the workspace** | Opens the running host's workspace on this PC. |
| **Customer control center** | Renewals, missing items, approval checks, and follow-up tracking. |
| **Proof builder** | Desktop tool that fills the two-page Printing & Encoding Proof, including the encoding breakdown. |
| **Label Spec Builder** | Lays out a new label and prints its proof sheet, on this PC only. Open it from the host to share specs and send proofs to the library. |
| **Setup & access** | Room network access, hosted access mode, registry source, and restoring the bundled registry. |
| **Verification & support** | Live registry check, full PDF link check, full release checks (tests), offline sample, coverage report, **Clean up old files**, **Undo last cleanup**, desktop shortcut. |

## Ground rules

These are deliberate and the app enforces most of them:

- **The master workbook is the source of truth.** Never use *Restore bundled registry* on a working install;
  it replaces the live registry with the 808-proof sample.
- **Only one PC publishes.** Run one management window or one shared host with management at a time.
- **Nothing is deleted.** Replaced proofs go to `_Superseded_Proofs`, duplicate copies go to `_Cleanup`,
  deleted specs go to `_Label_Specs\_Deleted`, and every workbook change makes a timestamped backup first.
- **No automatic publishing.** An administrator enters the customer approval date and ticks the confirmation
  before any proof goes live. Proofs on hold are never shown to QA.
- **Badges are advice, not a release gate.** The app does not block production orders; staff still check
  the artwork and the approval.
- **Private network only.** The browser host is for the encoding-room network. Never expose it to the
  internet; remote management requires HTTPS.

## Where things live

```
Z:\Proofs\                              proof root (configurable)
  <Customer>\                           one folder per customer; published proofs and dropped-in PDFs
  _Proof_Registry\Proof_Registry.xlsx   live master registry
  _Proof_Registry\Proof_Registry_Customer_Control.json   follow-up tracker
  _Proofs_On_Hold\<Proof ID>\           proofs waiting for customer approval (hidden from QA)
  _Label_Specs\                         shared label specs from the Spec Builder (_Deleted inside)
  _Superseded_Proofs\                   archived old versions (after a replace)
  _Cleanup\<date_time>\                 duplicate copies moved aside, with cleanup_log.csv

<install folder>\
  Launch_Proof_Library.bat              start here (--start = Start everything)
  START_HERE.txt, WHAT_IS_NEW_V2_27.txt the only notes in the folder; older ones are in docs\RELEASE_HISTORY.md
  Host_Configuration.json               this PC's host settings (keep it on upgrade)
  Active_Items_Import_Template.csv      template for importing the active item list
  templates\Proof_Template.pdf          the fillable two-page Printing & Encoding Proof
  app\                                  the application
  Update_Backups\                       updater backups (Clean up old files keeps the newest)
  _Archive\Cleanup_<date_time>\         files moved by Clean up old files, with cleanup_log.csv
```

Folders whose names start with `_` are never scanned for new proofs.

## Support checklist

If something looks wrong, in this order:

1. **Verification & support > Live registry check**: confirms the workbook loads and shows the proof counts.
2. **Verification & support > Full PDF link check**: confirms every registered PDF exists and matches its stored hash.
3. Browser clients: open `http://<host>:8765/health` from the client PC. It reports the host's version. See
   *Troubleshooting* in [docs/SETUP_AND_HOSTING.md](docs/SETUP_AND_HOSTING.md#troubleshooting).
4. The launcher shows task output at the bottom of its window, and saves logs to
   `%LOCALAPPDATA%\Proof_Library\Launcher\`.
5. To see which version ran on a PC and when, open `%LOCALAPPDATA%\Proof_Library\Version_History.csv`
   (one line per launcher or host start).
