# Developer guide

For anyone changing Proof Library's code, running its tests, or preparing a release.

## Design principles

These shape almost every module, so keep them when you change things:

- **Standard library plus vendored packages only.** Tkinter for the desktop, `http.server` for the browser host,
  plain HTML/CSS/JS for the browser app in `app/web` (see [HTML_APP.md](HTML_APP.md)), no frameworks or
  external web assets. openpyxl, et_xmlfile, pypdf and typing_extensions are vendored
  in `app/_vendor` and loaded by `bundled_runtime.py`. Nothing is ever pip-installed at runtime.
- **The Excel workbook is the database.** The master registry is an `.xlsx` on the proof share. Reads use a fast
  direct XML reader (`proof_lookup.py`); writes go through openpyxl with staging, a lock, a backup, and validation.
- **Never delete, never auto-publish.** Replaced PDFs are archived, duplicates are moved to `_Cleanup`, every
  workbook write is preceded by a backup, and a person confirms every publication.
- **Recheck before acting.** Caches are hints only. Opening a PDF, publishing, and showing proof details all
  recheck the live registry and file hash.
- **Read-only by default.** QA paths can't write. The browser host serves only registered PDFs, never arbitrary
  paths, and management needs a password and HTTPS when remote.

## Repository layout

```
Launch_Proof_Library.bat        Windows entry point: finds Python 3.10+ with Tk, sets PYTHONPATH=app\_vendor,
                                runs app\launcher.py with -S (no site-packages)
Host_Configuration.json         per-install settings (see SETUP_AND_HOSTING.md)
Active_Items_Import_Template.csv
README.md, docs/                current documentation
templates/Proof_Template.pdf    fillable two-page Printing & Encoding Proof (built by tools/build_proof_template.py)
*.txt                           release notes and verification logs from each version (historical)
app/
  _vendor/                      vendored third-party packages (do not edit)
  assets/                       icons and images
  web/                          the browser app (V3.0): index.html, css/, js/, label-spec/ (Spec Builder)
  Proof_Registry_Optimized.xlsx bundled sample / first-install registry (808 reviewed proofs)
  *.py                          application modules (below)
  test_*.py                     unittest suites
  *_gui_test.py, *_smoke_test.py  desktop GUI checks, run as scripts
updater/                        in-place updater source (bat scripts, updater.py, baseline manifest)
tools/                          build_updater.py, test_updater.py (updater), build_proof_template.py (template PDF),
                                dev_server.py (run the app locally on sample data)
```

## Modules

| Module | Responsibility |
| --- | --- |
| `version.py` | **Single source of the version** (`VERSION`, `RELEASE_DATE`, `RELEASE_NAME`), window titles, and the per-PC start log `Version_History.csv`. |
| `launcher.py` | Launcher window (Start everything plus the right-click menu in `menu_items()`) and CLI flags (`--start`, `--qa-only`, `--host`, `--host-only`). Runs each workspace as a subprocess; `TASKS` defines what each button runs. |
| `bundled_runtime.py` | Verifies and loads the vendored packages. |
| `branding.py` | Window icons, header mark, splash screen. |
| `proof_lookup.py` | Registry reader (direct XLSX XML parsing), `Proof` records, PDF resolution with hash verification, and the desktop Proof Search / Proof Management window. `--check` and `--verify-pdfs` run the CLI checks. |
| `new_proof_scanner.py` | New-proof discovery (incremental, cached by file signature), candidate review, canonical PDF naming, and `publish()`: lock, stage, backup, append or replace, archive to `_Superseded_Proofs`. Also the New proofs monitor UI and V2.21 auto-match. |
| `proof_info.py` | Reads proof details from the proof template's form fields (V2.22.1) or a PROOF INFO text block (V2.22), including a builder-assigned Proof ID. See [PROOF_TEMPLATE.md](PROOF_TEMPLATE.md). |
| `epc_engine.py` | EPC encoding and decoding: SGTIN-96, SSCC-96, USDOD-96, GRAI-96, GRAI-170, GIAI-96, GIAI-202. |
| `encoding_breakdown.py` | Turns an EPC into the proof's Encoding Breakdown rows (tag URI, bit map, field table, first five tags). |
| `proof_builder.py`, `proof_builder_gui.py` | Desktop Proof Builder: fills `templates/Proof_Template.pdf` with job details, label snippet, and encoding breakdown. |
| `label_specs.py` | Host side of the Label Spec Builder (`app/web/label-spec`): shared specs in `<root>/_Label_Specs` (atomic writes, `_Deleted` on delete), proof template data. |
| `proof_handoff.py` | Proofs on hold (V2.24): assigns the Proof ID, fills the template, stores `_Proofs_On_Hold/<id>/` (`proof.pdf`, `job.json`, `versions/`), and approve-and-publish (replace included) or cancel. |
| `handoff_gui.py` | Desktop *Proofs on hold* window in the Proof Monitor. |
| `workspace.py` | JSON for the Find a proof tab (`/api/search`, `/api/proof/<id>`), admin tab counts, and `/embed.js` for the classic pages. |
| `web_api.py` | V3.0 JSON API behind the admin tabs of the HTML app (`/manage/api/...`): new PDFs, proofs on hold, follow-ups. |
| `proof_cleanup.py` | V2.21 duplicate cleanup: moves verified-redundant copies to `_Cleanup/<timestamp>/` with `cleanup_log.csv`, and restores a batch. |
| `monitor_state.py` | Session-scoped "new proof" notifications, no GUI or workbook dependencies. |
| `proof_age.py` | Date parsing and two-year anniversary screening. |
| `customer_policy.py` | Approval validation, the approval note format stored in the Notes cell, and renewal assessment. |
| `qa_workflow.py` | QA triage buckets and badges (renewal, approval, upcoming, documented, attention). |
| `customer_control.py` | Customer Control Center: active item list, follow-up tracker (`<stem>_Customer_Control.json`), desktop UI. |
| `coverage_audit.py` | Read-only coverage report against an active item CSV. |
| `registry_source.py` | Reads `Host_Configuration.json` for the proof root and workbook, diagnoses a registry, saves the chosen source. |
| `install_registry.py`, `restore_bundled.py` | Guarded installation of the bundled registry (preview, backup, typed confirmation). |
| `lan_setup.py` | Room network dialog: private address and CIDR validation, firewall command text. |
| `hosted_management.py` | Hosted access dialog, password hashing (PBKDF2), sessions, CSRF, and the browser management pages. |
| `web_host.py` | The browser host: `ThreadingHTTPServer` with client allowlist, optional TLS, registry cache, and all routes (the HTML app in `app/web` and `/api/info`, classic QA, Spec Builder, `/health`, `/manage/*`). |
| `web_ui.py` | Shared HTML/CSS for all browser pages. |

### Browser routes

| Route | Notes |
| --- | --- |
| `/` | One-page workspace (or the classic search page with `"home_page": "classic"`, or when a query string is given) |
| `/search` | Classic QA search page |
| `/proof/<id>`, `/pdf/<id>` | Proof details and verified PDF |
| `/api/search`, `/api/proof/<id>` | Read-only JSON for the workspace (same rules as QA search) |
| `/workspace.js`, `/workspace.css`, `/embed.js` | Workspace assets; `embed.js` hides a page's header inside the workspace |
| `/revision`, `/health` | Registry revision for auto-refresh; status, mode, revision, version, start time |
| `/label-spec`, `/label-spec/api/specs[/...]` | Spec Builder page and shared spec storage (same-origin JSON only, under 1 MB) |
| `/label-spec/api/jobs`, `/label-spec/api/library[/...]` | Send to Proof Library, hold status, current proofs for an item |
| `/label-spec/proof-template.json`, `/label-spec/proof-template.pdf` | Template field list and filled proof PDF |
| `/manage`, `/manage/review`, `/manage/pdf`, `/manage/status`, `/manage/api/summary` | Management pages and tab counts (signed in) |
| `/manage/holding`, `/manage/holding/pdf`, POST `/manage/holding/release`, `/manage/holding/cancel` | Proofs on hold |
| `/manage/customer-control`, `*.csv` exports (`coverage`, `age-report`, `customer-control`, `customer-history`) | Follow-ups and Reports |
| POST `/manage/login`, `/logout`, `/scan`, `/preview`, `/publish`, `/control/*` | Management actions, CSRF and origin checked |

## Data formats

**Registry workbook.** Sheets used by the app:

- `Proof Registry`: the master. Headers on row 4, 21 columns: Proof ID, Customer, UPC / Non-UPC,
  UPC / Item Number, Label Size, Width, Height, Units, Date Last Modified, PDF Path, Source Path, Source Type,
  PDF SHA-256, Extraction Quality, Review Status, Notes, Conversion Status, Last Scanned, Duplicate Status,
  Item Description, Size Source. Only `Review Status = Reviewed` rows are visible to QA.
- `Proof Search`: a derived search table (11 columns), rebuilt by the publisher.
- `Proof Revisions`: replaced rows, plus Superseded At, Replacement Proof ID, Previous Actual PDF Path,
  Archived PDF Path.
- `PDF Inventory`: historical inventory used to exclude old duplicates. Historical recovery is disabled.

The publisher refuses to write a workbook whose headers don't match exactly (`HEADERS` and `SEARCH` in
`new_proof_scanner.py`). Proof IDs look like `PF-` plus 16 hex digits. Stored PDF paths use the `Z:\Proofs\...`
form and are mapped onto the configured proof root.

**Approval record.** Appended to the Notes cell as `Customer approval record: {"date":"YYYY-MM-DD","reference":"..."}`
(see `customer_policy.py`). Since V2.24.1 only the date is required and `reference` is usually empty; a date
alone counts as documented. Don't edit these by hand.

**Specs and held proofs.** One `.json` per spec in `<root>/_Label_Specs`; each held proof is a folder in
`<root>/_Proofs_On_Hold/<Proof ID>/`. Both live under `_` folders, so the scanner and cleanup ignore them.

**Customer control sidecar.** `<workbook stem>_Customer_Control.json` beside the workbook, with a lock file,
optimistic revision checks, and rolling backups.

**Locks.** Publishing, approval documentation, and cleanup share `<workbook>.publish.lock`. The workbook is also
refused while Excel's `~$` owner file exists.

## Running the tests

Needs Python 3.10+ with Tk. Run from the `app` folder so the modules import each other.

Windows (Command Prompt):

```bat
cd app
set PYTHONPATH=_vendor
python -m unittest test_bundled_restore test_coverage test_customer_control test_hosted_management test_incremental test_lan_setup test_monitor test_optimization test_proof_age test_proof_builder test_publish_naming test_registry_source test_release test_revisions test_v219_optimization test_v220_workflow test_v221_cleanup test_v2221_proof_form test_v222_proof_info test_v223_label_specs test_v224_handoff test_v225_workspace test_v227_start_cleanup test_v26 test_v300_html_app test_v320_operators test_version test_web_host
```

Linux or a CI box (Tk needs a display, so use Xvfb; on Ubuntu install `python3-tk` and `xvfb`):

```sh
cd app
PYTHONPATH=_vendor xvfb-run -a python3 -m unittest $(ls test_*.py | sed 's/\.py$//')
```

Expected on V2.27.0: **184 tests, 1 skipped, OK.** Don't use `unittest discover`; pass the module names as above.

Desktop GUI checks are separate scripts, each run on its own from `app` with the same `PYTHONPATH`, for
example `python integrated_gui_test.py` and `python integrated_gui_test.py --qa-only`. The full list is the
`'tests'` entry in `TASKS` in `launcher.py`, which is also what **Full release checks** runs.

All tests use temporary folders and the bundled workbook. None touch `Z:\` or a live registry.

## Making a change

1. Branch from the latest release branch.
2. Keep the principles above. In particular, any new write path must take the publish lock, back up first,
   and recheck the registry before committing.
3. Add a `test_*.py` (or extend one) for the behaviour. GUI-visible changes should also pass the relevant
   `*_gui_test.py`.
4. Run the full unittest command and the GUI checks.

## Cutting a release

1. Bump `VERSION`, `RELEASE_DATE`, and `RELEASE_NAME` in `app/version.py`. Nothing else holds the version.
2. Add any new `test_*.py` suite to the `'tests'` list in `launcher.py` so **Full release checks** runs it.
3. Write `WHAT_IS_NEW_V<x>.txt` (what changed, files changed, verification done) and update `README.md`
   and these docs where behaviour changed. Move the previous `WHAT_IS_NEW_*.txt` into the top of
   `docs/RELEASE_HISTORY.md`, delete it from the repo, and add its name to `RETIRED` in `app/install_cleanup.py`
   so installs archive the old copy (the builder skips retired files).
4. Run all tests and GUI checks.
5. Build the full ZIP from the repository layout as-is (the repo mirrors the ZIP), and the in-place updater
   for existing installs:

   ```sh
   python tools/build_updater.py --baseline <extracted V2.20 full release> --out <dir>
   python tools/test_updater.py <built updater> <extracted V2.20 full release>
   ```

   The updater detects the installed version from `app/version.py` (V2.22 and later) or the launcher title
   (V2.17 to V2.20). It must keep `Host_Configuration.json`, the live workbook, `_Customer_Control.json`, and
   the proof folders untouched, back up replaced files to `Update_Backups`, and support rollback.
6. Test on the real Windows host and a second encoding-room PC before rolling out.
