# Release history

Earlier releases shipped these notes as separate `.txt` files in the install folder.
From V2.27.0 they are collected here instead, newest first, and **Start everything** / **Tidy up > Clean up old files**
moves the old copies out of the install folder into `_Archive`. The current guides are in this `docs` folder.

The V2.19 and V2.20 test logs (`app\RELEASE_TEST_RESULTS.txt`, `app\V2_19_TEST_LOG.txt`, `app\V2_20_FULL_TEST_LOG.txt`)
are kept in the project's git history.

## WHAT_IS_NEW_V3_4_1.txt

```text
PROOF LIBRARY V3.4.1 - SUPERSEDE A PROOF FOR A SLIGHTLY DIFFERENT ITEM
=====================================================================
Includes everything up to V3.3.0 (see docs\RELEASE_HISTORY.md).

CONFIRM AND SUPERSEDE
"Send to Proof Library" used to refuse when the proof named in Replaces
Proof ID was for a different item, for example PF-409C8C1AA703CD3A for
item "087958235302 LSC" and a new proof for "087958235302". Now it asks:
   Check before sending: PF-... is for item 087958235302 LSC, but this
   proof is for 087958235302. Confirm only if this proof really
   supersedes it.
   [Yes, this proof supersedes PF-.... Send it]   [No, let me fix it]
Yes sends it on hold as usual. Proofs on hold shows "a different item,
confirmed when sent", and Approve and publish replaces the old proof:
the new proof keeps its own item number and type, and the old PDF is
archived in _Superseded_Proofs (never deleted). The same goes for a
different item type (UPC / Non-UPC). Same-item replacements work as
before, with no extra question.

Still checked: the old proof must be an active proof in the library,
and the customer approval date and the "customer approved this exact
proof" tick are still needed to publish.

FILES CHANGED
   app\proof_handoff.py, app\new_proof_scanner.py, app\web_host.py,
   app\web_api.py, app\web\js\holds.js,
   app\web\label-spec\label_spec_bridge.js, app\version.py (3.4.1),
   app\install_cleanup.py (WHAT_IS_NEW_V3_3.txt retired)
   tests: test_v224_handoff.py, test_v320_operators.py,
   test_v227_start_cleanup.py
   README.md, START_HERE.txt, docs\PROOFS_ON_HOLD.md,
   docs\RELEASE_HISTORY.md

VERIFICATION
   Automated tests pass, including sending, approving and publishing a
   confirmed supersede (old proof replaced and archived). In a browser
   with the demo data: started from PF-409C8C1AA703CD3A, sent the proof
   for 087958235302, got the question, confirmed, and it went on hold;
   Proofs on hold showed the confirmation. Not yet tested on the real
   Windows host.
```

## WHAT_IS_NEW_V3_3.txt

```text
PROOF LIBRARY V3.3.0 - EASIER FOR OPERATORS
============================================
Includes everything up to V3.1.0 (see docs\RELEASE_HISTORY.md).
V3.2.0 was the first try-out build of these changes; this updater
upgrades any V3.2.0 build (and V2.17 to V3.1.0) to V3.3.0.

ONE SEARCH BOX
Operators scan or type into one box and it works out what they mean:
   UPC or item       087818100634
   Customer          AB&R
   Job number        Job 10001   (or just 10001, see JOB NUMBERS)
   Label size        4x2, 4 x 2 in, 2.126x1.339
   Proof ID          PF-...

SIMPLE FOR OPERATORS, IN-DEPTH TOOLS UNDER ADMIN
Before sign-in the page shows three tabs: Find a proof, Build a proof and
Admin, and Find a proof shows only the search box and results. Signing in
on the Admin tab shows the four admin tabs (Proofs on hold, New PDFs,
Follow-ups, Reports), the review shortcut chips, More filters and the
Customer follow-up button. Sign out (top right) folds them away again.

ADMIN SIGN-IN: User Admin, Password ADMIN1234
Until Proof Library is joined up with Job Manager, admins sign in with
user Admin and password ADMIN1234. To use the password set in Setup &
access instead, add  "temporary_admin_login": false  to
Host_Configuration.json and restart the host. As before, Proof Management
must be turned on in Setup & access, and admin sign-in from other PCs
needs HTTPS.

JOB NUMBERS (READY FOR JOB MANAGER)
Job Manager does not send job numbers yet. Until it does, link a job to
its proof with a row in Z:\Proofs\_Job_Links\Job_Links.csv:
   Job Number,Proof ID,UPC / Item,Customer,Label Size
   12345,PF-87CC81B2C2E6CBFE,,,
   12346,,087818100634,,
Only Job Number is required. When Job Manager is linked it can write that
file, open http://<host>:8765/?job=12345, or ask /api/job/12345.
A job that is not linked says so in plain words.

BOGLE FONT IN THE LABEL EDITOR
The label editor's Font list now has Bogle and Bogle Black. The fonts
ship with the app (app\web\fonts), so every encoding-room PC shows them
even if Bogle is not installed in Windows. B and I use the real Bogle
Bold and Italic. The label snippet on the filled proof PDF uses Bogle
too. Bogle is a licensed font: keep it inside the team's app.

SCAN AND GO
   - One match (a scanned UPC, job or Proof ID) opens its details by
     itself. No extra click.
   - The search text stays selected, so the next scan replaces it.
   - Results update as you type. Esc clears the search.
   - When nothing matches, the page says what to do next.

WHAT TO DO WITH THIS PROOF
Proof details open with a coloured box that says what to do:
   green   Customer approval is on file. Check the PDF matches the job.
   amber   No approval on file, or renewal due soon: ask your lead.
   red     Renewal required: do not encode from this proof yet.
This is the same rule as before ("request an updated customer-approved
proof before encoding"), just said per proof.

SMALLER TIDY-UPS
   "808 proofs in the library", "1 result", empty shortcut chips hidden,
   sizes, Proof IDs and status tags no longer wrap.

FILES CHANGED
   app\web\index.html, app\web\js\main.js, app\web\js\find.js,
   app\web\js\core.js, app\web\css\app.css, app\job_links.py (new),
   app\workspace.py, app\proof_lookup.py, app\web_host.py,
   app\hosted_management.py, app\version.py (3.3.0),
   app\web\fonts\Bogle-*.otf (6 files), app\web\label-spec\ (builder
   fonts and proof snippet), app\label_specs.py, updater\updater.py (.otf),
   app\install_cleanup.py (WHAT_IS_NEW_V3_1.txt and V3_2 retired),
   updater (one version can have several verified builds), tools\dev_server.py
   tests: test_v320_operators.py, test_v227_start_cleanup.py
   README.md, START_HERE.txt, docs\ONE_PAGE_WORKSPACE.md,
   docs\HTML_APP.md, docs\SETUP_AND_HOSTING.md, docs\RELEASE_HISTORY.md

VERIFICATION
   Automated tests pass. In a browser with the demo data: scanned a UPC,
   searched Job 10003 and 4x2, opened /?job=10001, an unlinked job, Esc,
   wrong password refused, signed in as Admin / ADMIN1234, signed out;
   set a label item to Bogle and checked the editor and proof PDF snippet.
   Not yet tested on the real Windows host.
```

## WHAT_IS_NEW_V3_2.txt

V3.2.0 was a try-out build of the V3.3.0 changes (see `WHAT_IS_NEW_V3_3.txt`); its notes were folded into V3.3.0.

## WHAT_IS_NEW_V3_1.txt

```text
PROOF LIBRARY V3.1.0 - BUILD A PROOF FLOWS BETTER
==================================================
Includes everything up to V3.0.0 (see docs\RELEASE_HISTORY.md).

THE LABEL EDITOR POPS OUT
On the Build a proof tab, the Label step now shows the label as a clean
preview with two buttons:
   Edit label          opens the label editor over the whole window
   Next: encoding      carries on to the tag settings
All label changes happen in the label editor: quick layouts, label size,
adding text, barcode, EPC mark or images, clicking an item to change its
font, size and position, and the item description, item number and UPC.
Changes save as you go. "Done, back to builder" (or Esc) brings you back
to the builder with the updated preview.

ONE PAGE, NO FRAME
The builder now sits flush inside the Proof Library page instead of in a
separate bordered box.

FILES CHANGED
   app\web\label-spec\label_spec_builder.html (pop-out added at the end;
   the rest of the builder is unchanged), app\web\js\main.js,
   app\web\css\app.css, app\version.py (3.1.0), app\install_cleanup.py
   (WHAT_IS_NEW_V3_0.txt moved to docs\RELEASE_HISTORY.md)
   tests: test_v223_label_specs.py
   README.md, START_HERE.txt, docs\LABEL_SPEC_BUILDER.md

VERIFICATION
   Automated tests pass. In a browser: opened the label editor from the
   preview, picked and changed an item, typed label text, returned with
   Done, went on to Encoding. Not yet tested on the real Windows host.
```

## WHAT_IS_NEW_V3_0.txt

```text
PROOF LIBRARY V3.0.0 - ONE HTML APP
====================================
Includes everything up to V2.28.0 (see docs\RELEASE_HISTORY.md).

THE BROWSER WORKSPACE IS NOW ONE HTML APP
Every browser screen lives in one folder, app\web, as plain HTML, CSS and
JavaScript files that can be edited directly (no build step, nothing to
install). The tabs look and work the same:
   Find a proof, Build a proof, Proofs on hold, New PDFs, Follow-ups, Reports
What changed for users:
   - Proofs on hold, New PDFs and Follow-ups are now part of the page
     itself instead of older pages shown inside it.
   - Sign in once from any admin tab; a Sign out button sits top right.
   - Every rule is unchanged and still checked by the host: approval date,
     the "I verified this exact proof" tick, a fresh check before
     publishing, held proofs hidden from QA, replaced PDFs archived.

THE HOST IS SMALL
The host (Start everything) still runs on the server PC. It reads
Z:\Proofs and the registry, serves the app, and answers a JSON API
(app\web_api.py). Old bookmarks (/search, /manage) keep working.

FOR THE PEOPLE CHANGING THE APP
   docs\HTML_APP.md explains the files, the API and how to work together
   on GitHub. "python tools\dev_server.py --demo" runs the whole app on
   your own PC with sample data, no Z: drive needed.

FILES CHANGED
   app\web\ (new: index.html, css\app.css, js\*.js)
   app\web\label-spec\ (Label Spec Builder, moved from app\assets)
   app\web_api.py (new), app\web_host.py, app\workspace.py,
   app\label_specs.py, app\branding.py (Tk only loaded by desktop windows),
   app\install_cleanup.py, app\launcher.py, app\version.py (3.0.0)
   tools\dev_server.py (new)
   tests: test_v300_html_app.py (new), test_v225_workspace.py
   README.md, START_HERE.txt and docs updated, docs\HTML_APP.md (new)

VERIFICATION
   193 automated tests pass (1 skipped). Every tab was driven in a
   browser: sign in, review and publish a new PDF, approve a proof on
   hold, save a follow-up, Label Spec Builder loads.
   Not yet tested on the real Windows host or a second encoding-room PC.
```

## WHAT_IS_NEW_V2_28.txt

```text
PROOF LIBRARY V2.28.0 - CLEAN LAUNCHER WITH A RIGHT-CLICK MENU
==============================================================
Includes everything up to V2.27.0 (see docs\RELEASE_HISTORY.md).

THE LAUNCHER IS NOW ONE BUTTON
The launcher looks like the one-page workspace (light background, white
card, blue button) and shows only:
   - Proof Library, its version and the shared host's address,
   - the Start everything button (tidy up, start the host if needed, open
     the workspace),
   - a status line, and task output when a check runs.

EVERYTHING ELSE IS IN THE RIGHT-CLICK MENU
Right-click anywhere in the launcher (or press "... More", or Shift+F10).
The menu follows the workspace tabs:
   Find a proof (QA search)
   Build a proof > Label Spec Builder, Proof builder (two-page proof)
   Proofs on hold and new PDFs (Proof Management)
   Follow-ups (Customer control center)
   Reports > Current proof coverage report
   ---
   Shared host > Open the workspace, Start shared browser host only
   Setup & access > room network, hosted access, registry source,
                    restore bundled registry
   Checks & support > live registry check, full PDF link check,
                      full release checks, offline sample
   Tidy up > Clean up old files, Undo last cleanup
   ---
   Create desktop shortcut, Exit
While a check or window is running, the menu items are greyed out.

FILES CHANGED
   app\launcher.py, app\version.py (2.28.0), app\install_cleanup.py
   (WHAT_IS_NEW_V2_27.txt is now in docs\RELEASE_HISTORY.md and is archived
   by Tidy up), START_HERE.txt, WHAT_IS_NEW_V2_28.txt (new)
   tests: launcher_smoke_test.py, test_v227_start_cleanup.py
   README.md and docs updated
```

## WHAT_IS_NEW_V2_27.txt

```text
PROOF LIBRARY V2.27.0 - START EVERYTHING IN ONE CLICK, TIDY INSTALL FOLDER
==========================================================================
Includes everything up to V2.26.0. Older release notes are now collected in
docs\RELEASE_HISTORY.md instead of separate .txt files.

START EVERYTHING
The launcher opens with a "Start Proof Library" card at the top. Its
"Start everything" button does, in one click:
   1. Tidy up: if the install folder holds files this version no longer
      needs, it lists them and asks once. Yes moves them to _Archive,
      No leaves them, Cancel stops.
   2. If the shared host is already answering at its configured address,
      it just opens the one-page workspace.
   3. Otherwise it starts the shared browser host (with its management
      window) and opens the workspace in your browser.
If this PC is still set up to host for itself only, it says so once before
starting. The desktop shortcut (Verification & support > Create desktop
shortcut) now starts everything directly; re-create it to get this.
Launch_Proof_Library.bat --start does the same from a script.

CLEAN UP OLD FILES
Verification & support > "Clean up old files" and "Undo last cleanup".
Files are MOVED, never deleted, to <install>\_Archive\Cleanup_<date_time>\
with cleanup_log.csv. What it moves:
   - old release notes, verification notes and test logs (V2.16 to V2.26),
   - Python caches and leftover updater temp files,
   - older backups in Update_Backups (the newest, used by
     Rollback_Last_Update.bat, is always kept),
   - duplicate downloads such as "launcher (1).py",
   - updater folders or zips saved inside the install folder,
   - launcher logs older than 30 days.
It never touches the proof share, the registry workbook, Customer_Control
or Host_Configuration.json, the bundled packages, or any current file.
Delete an _Archive\Cleanup_... folder yourself once you are happy.

ALSO FIXED
"Full release checks" now also runs the V2.24 proofs-on-hold and V2.25
workspace tests, and the new V2.27 tests.

FILES CHANGED
   app\launcher.py, app\install_cleanup.py (new), app\create_shortcut.vbs,
   app\version.py (2.27.0), START_HERE.txt, WHAT_IS_NEW_V2_27.txt (new)
   tests: test_v227_start_cleanup.py (new)
   docs\RELEASE_HISTORY.md (new), README.md and docs updated
   No longer shipped (moved to _Archive by the cleanup): 17 old root .txt
   notes and 3 old test logs in app\.
```

## WHAT_IS_NEW_V2_26.txt

```text
PROOF LIBRARY V2.26.0 - EDIT ANY ITEM ON THE LABEL
==================================================
Includes everything in V2.25.0 (see WHAT_IS_NEW_V2_25.txt).

Build a proof (Label Spec Builder) has a new "Edit item" panel under the label.
Click any item on the label (description, item number, UPC, barcode, EPC mark,
image or an added item) and change it there:
   - Text: type the text right in the panel.
   - Font size in points, font (Arial Narrow, Arial Black, Verdana, Tahoma,
     Times New Roman, Georgia, Courier New, Consolas or the standard font),
     Bold, Italic, Underline.
   - Size in percent (barcodes, EPC marks and images too).
   - Exact position in inches from the left and top, nudge buttons, and the
     arrow keys (hold Shift to move 10 times as far).
   - Center left to right, center top to bottom, or snap to an edge.
   - Put back (undo this item's changes) and Remove from label.
Fonts and styles are saved with the spec and show on the spec sheet, the label
snippet on the proof and the PDF sent to the Proof Library. Specs saved before
V2.26 open unchanged.

Tip: a font must be installed on the PC that opens the spec sheet or proof;
otherwise the browser shows the nearest font it has.

FILES CHANGED
   app\assets\label_spec_builder.html, app\version.py (2.26.0)
   tests: test_v223_label_specs.py
   docs\LABEL_SPEC_BUILDER.md
```

## WHAT_IS_NEW_V2_25.txt

```text
PROOF LIBRARY V2.25.0 - ONE-PAGE WORKSPACE
==========================================
Includes everything in V2.24.1 (see WHAT_IS_NEW_V2_24_1.txt).
Guide: docs\ONE_PAGE_WORKSPACE.md

1. The host's home page (http://<host>:<port>/) is now one workspace page with
   tabs across the top, in the same look as the Label Spec Builder:
   - Find a proof: scan or search, filters, and proof details open beside the
     results (no separate page). Read-only, exactly the same rules as before.
   - Build a proof: the Label Spec Builder, inside the page.
   - Proofs on hold, New PDFs, Follow-ups (Customer control center) and Reports
     (CSV downloads): administrator tabs, shown only when the host runs with
     management turned on. They still need the management sign-in.
   Counts on the tabs (proofs on hold, new PDFs, overdue follow-ups) update by
   themselves. "Build a new proof from this one" starts a Spec Builder spec
   from the selected proof.

2. Every browser page now uses the Spec Builder's look (light, compact, blue).

3. The old QA search page is still at /search, and old bookmarks such as
   /?q=012345678905 still open it. To keep the old page as the home page, add
   "home_page": "classic" to Host_Configuration.json.

4. Launcher: "Open the one-page workspace in your browser".

5. Fix: browser sign-in to Proof Management. Pages now send
   Referrer-Policy: same-origin, so Chrome and Edge send the page's own origin
   with forms (they sent "null" before, which the host rejected).

SAFEGUARDS (unchanged)
   QA search is read-only. Management needs the password (and HTTPS for
   remote use). Publishing needs the approval date and the confirm tick.
   Proofs on hold never appear to QA. Replaced PDFs are archived, not deleted.
   Pages can only be framed by the host itself; the workspace cannot be framed.

FILES CHANGED
   app\workspace.py (new), app\web_host.py, app\web_ui.py, app\label_specs.py,
   app\launcher.py, app\version.py (2.25.0), app\assets\label_spec_bridge.js
   tests: test_v225_workspace.py (new), test_web_host.py,
   test_hosted_management.py, test_coverage.py, test_v223_label_specs.py
   docs\ONE_PAGE_WORKSPACE.md (new)
```

## WHAT_IS_NEW_V2_24_1.txt

```text
PROOF LIBRARY V2.24.1 - APPROVAL DATE ONLY
==========================================
Includes everything in V2.24.0 (see WHAT_IS_NEW_V2_24.txt).

1. The approval reference (email / ticket) is no longer asked for.
   Publishing still needs the actual customer approval date and the
   confirmation tick. Removed from:
   - the proof template (the "Approval email / ticket" box in Customer Approval),
   - the Label Spec Builder's Proof Library section,
   - Proofs on hold (desktop and browser), new-proof publishing (desktop and
     browser) and "Document existing approval" in the Customer control center.

2. A recorded approval date alone now counts as documented approval in QA
   ("Approval documented"), in renewal reports and in the Customer control
   center. References already in the registry are kept.

3. Proof details show "Customer approval date" (the reference line is gone).

FILES CHANGED
   app\version.py (2.24.1), app\customer_policy.py, app\qa_workflow.py,
   app\web_host.py, app\hosted_management.py, app\customer_control.py,
   app\new_proof_scanner.py, app\handoff_gui.py, app\proof_handoff.py,
   app\label_specs.py, app\assets\label_spec_bridge.js
   templates\Proof_Template.pdf, tools\build_proof_template.py
   tests: test_customer_control.py, test_v224_handoff.py
   docs\PROOFS_ON_HOLD.md, docs\PROOF_TEMPLATE.md, docs\LABEL_SPEC_BUILDER.md
```

## WHAT_IS_NEW_V2_24.txt

```text
PROOF LIBRARY V2.24 - SPEC BUILDER SENDS PROOFS TO THE LIBRARY
===============================================================
Includes everything in V2.23 (see WHAT_IS_NEW_V2_23.txt).
Guide: docs\PROOFS_ON_HOLD.md

1. Send to Proof Library (Label Spec Builder, opened from the host)
   The proof sheet has a new "Proof Library" section and a
   "Send to Proof Library" button. The host gives the proof its Proof ID,
   fills the proof template (Proof ID, Replaces Proof ID and all job details),
   puts it on hold and downloads the same PDF to send to the customer.

2. Proofs on hold until the customer approves
   Held proofs live in <proof root>\_Proofs_On_Hold\<Proof ID>\ and are hidden
   from QA search, PDF links and the new-proof monitor. Sending again while it
   is on hold updates it and keeps the Proof ID (older versions are kept).

3. Approve and publish in one step, already replaced
   Proof Monitor > "Proofs on hold" (desktop) or Proof Management >
   "Proofs on hold" (browser). Enter the approval date and email / ticket,
   confirm, and it is published to QA. The proof in Replaces Proof ID is
   replaced and its PDF archived in _Superseded_Proofs. A customer's signed
   copy can be published instead (desktop). "Take off hold" keeps the files.

4. The builder and the library talk to each other
   - The builder shows whether its proof is on hold, published (and what it
     replaced) or taken off hold.
   - "Find the current proof for this item" lists the active proofs to
     replace. Starting from a proof's details page fills Replaces Proof ID.
   - Printer settings (font, print, speed, darkness, rewind) are copied from
     the proof being replaced when left blank.
   - Proofs on hold link back to the spec they were made from.

5. More proof details and a "what's missing" check
   New fields in the builder: Font type and size, Print, Printer speed,
   Printer darkness, Rewind orientation, Replaces Proof ID, Approval email /
   ticket, Item type. Builder notes print as Production Notes (new field on
   page 2 of the proof template). The builder lists what the proof still
   needs and blocks sending until customer, item, size, type and the
   builder's own review items are done.

6. The Proof Monitor keeps the Proof ID printed on a builder proof, when the
   PDF is dropped into a customer folder by hand.

Turn sending off with "proof_handoff": false in Host_Configuration.json.

FILES CHANGED
   app\version.py (2.24.0)
   app\proof_handoff.py, app\handoff_gui.py (new)
   app\assets\label_spec_bridge.js, app\label_specs.py, app\web_host.py,
   app\hosted_management.py, app\new_proof_scanner.py, app\proof_info.py
   app\test_v224_handoff.py (new, 17 tests)
   templates\Proof_Template.pdf (adds Production Notes), tools\build_proof_template.py
   docs\PROOFS_ON_HOLD.md (new), docs\LABEL_SPEC_BUILDER.md
```

## WHAT_IS_NEW_V2_23.txt

```text
PROOF LIBRARY V2.23 - LABEL SPEC BUILDER
========================================
Includes everything in V2.22.1 (see WHAT_IS_NEW_V2_22_1.txt).

1. Label Spec Builder is built in
   Lay out a new RFID label (size L / Y / S / B / W or custom, what prints,
   barcode, EPC scheme and serials), see it true-size and print its proof
   sheet. Open it from:
   - the launcher: "Label Spec Builder" button (opens in your browser, works
     offline on that PC), or
   - the shared browser host: "Label Spec Builder" in the top menu
     (http://<host>:8765/label-spec).
   Guide: docs\LABEL_SPEC_BUILDER.md

2. Start a spec from an existing proof
   Proof details (browser) has a "Start label spec" button. It opens the
   builder with the customer, UPC / item number and label size filled in.
   A standard size (for example 2.126 x 1.339 in) picks its size letter;
   any other size becomes a custom size.

3. Shared specs on the host
   When the builder is opened from the shared host, Save spec writes one
   .json file per spec to <proof root>\_Label_Specs, so every encoding-room
   PC sees the same list without picking a folder. Delete moves a spec to
   _Label_Specs\_Deleted (recoverable). Specs never publish proofs or change
   the registry. To keep the host fully read-only, set
   "label_specs_shared": false in Host_Configuration.json.

4. Proof template data
   The proof sheet has a "Proof template data" button. It downloads an
   .xfdf file whose field names match the fillable Proof Template
   (Customer, Part Description, UPC or Item Number, Label Size, PO, Inlay,
   Barcode Type, Encoding Scheme, Human Readable, Starting Serial,
   Item Type, Approved By, Approval Date). In Acrobat open the template,
   then Prepare Form > More > Import Data and pick the file.

FILES CHANGED
   app\version.py (2.23.0), app\label_specs.py (new)
   app\assets\label_spec_builder.html, app\assets\label_spec_bridge.js (new)
   app\web_host.py, app\web_ui.py, app\launcher.py
   app\test_v223_label_specs.py (new, 10 tests)
   docs\LABEL_SPEC_BUILDER.md (new)
```

## WHAT_IS_NEW_V2_22_1.txt

```text
PROOF LIBRARY V2.22.1 - PROOF TEMPLATE, PROOF BUILDER, ENCODING BREAKDOWN
=========================================================================
Includes everything in V2.22.0 (see WHAT_IS_NEW_V2_22.txt).

1. New two-page Printing & Encoding Proof (templates\Proof_Template.pdf)
   Page 1: label snippet, job details, print & encoding specifications and
   customer approval with signature. Page 2: Encoding Breakdown with the EPC,
   tag URI, bit map, bit-field table and first five tags.
   It stays a fillable PDF. Guide: docs\PROOF_TEMPLATE.md

2. Proof Builder (Launcher > Proof builder)
   Enter the job, paste an EPC or encode from a UPC / identifier, pick the
   label snippet, and save a finished proof PDF.
   Encoding uses the EPC engine (app\epc_engine.py): SGTIN-96, SSCC-96,
   USDOD-96, GRAI-96, GRAI-170, GIAI-96, GIAI-202.

3. The Proof Monitor reads the proof's form fields
   Customer, part description, item number / UPC, label size, item type,
   replaces proof ID, date approved, approval email / ticket and approved by
   pre-fill the review ("Proof form fields read"). No flattening needed.
   The text PROOF INFO block still works.

4. The updater also updates installations already at V2.22.0.

FILES CHANGED
   app\version.py (2.22.1), app\proof_info.py, app\new_proof_scanner.py,
   app\launcher.py (Proof builder button)
   app\epc_engine.py, app\encoding_breakdown.py, app\proof_builder.py,
   app\proof_builder_gui.py (new)
   app\test_v2221_proof_form.py, app\test_proof_builder.py (new, 9 tests)
   templates\Proof_Template.pdf, docs\PROOF_TEMPLATE.md (new)

VERIFICATION (cloud test host, disposable data)
   136 automated tests passed, 1 skipped as before.
   Still to do: build a proof on a team PC, open it in Acrobat, and confirm
   the Proof Monitor pre-fills it on the real host.
```

## WHAT_IS_NEW_V2_22.txt

```text
PROOF LIBRARY V2.22 - PROOF INFO BLOCK AND VERSION NUMBER
=========================================================
Includes everything in V2.21 (see WHAT_IS_NEW_V2_21.txt).

1. PROOF INFO block is read automatically
   The artwork team adds a labelled "PROOF INFO" text block to each proof
   (see docs/PROOF_INFO_BLOCK.md). The Proof Monitor reads it and pre-fills
   customer, type, UPC / item number, description and label size. A
   "Replaces Proof ID" links the new proof to the one it updates. Approval
   date and reference pre-fill the approval prompts (desktop and browser).
   Operators still check everything and confirm approval before publishing.

2. Version number everywhere
   app\version.py is the single source of the version (now 2.22.0).
   Shown in: launcher title and header, Proof Search and Proof Monitor
   window titles, every hosted web page header, and /health (version and
   start time). Each launcher and hosted-server start is logged to
   %LOCALAPPDATA%\Proof_Library\Version_History.csv with time, version,
   component, computer and app folder.

FILES CHANGED
   app\version.py, app\proof_info.py (new)
   app\new_proof_scanner.py, app\hosted_management.py, app\launcher.py,
   app\proof_lookup.py, app\web_host.py, app\web_ui.py
   app\test_v222_proof_info.py, app\test_version.py (new, 10 tests)
   docs\PROOF_INFO_BLOCK.md (artwork team guide)

VERIFICATION (cloud test host, disposable data)
   127 automated tests passed, 1 skipped as before. All 14 desktop checks passed.
   Still to do: test on the real Windows host and a second encoding-room PC.
```

## WHAT_IS_NEW_V2_21.txt

```text
PROOF LIBRARY V2.21 - AUTOMATIC UPDATES AND FOLDER CLEANUP
=========================================================
Goal: operators should never have to wonder which PDF is the right one.

1. New versions are recognised automatically
   When a new PDF lands in a customer folder and its filename (or the UPC /
   item number printed in it) matches exactly one existing proof for that
   customer, the monitor marks it "Updated version of PF-..." and fills in the
   customer, item, type, label size and description from the existing proof.
   The operator checks the details and clicks Publish once. The confirmation
   and the customer approval date / evidence are still required. The old PDF
   is archived to _Superseded_Proofs as before, so only the new proof remains
   in the customer folder. If more than one proof could match, nothing is
   guessed and the normal review applies.

2. Duplicate copies are cleared out of customer folders
   After every check, the monitor (or the hosted manager) moves redundant
   copies out of the customer folders into
       <proof folder>\_Cleanup\<date_time>\<original folder path>
   A file is moved only when another verified copy of the exact same bytes is
   kept: the registered proof, its superseded archive, or (for identical new
   files in the same folder) the copy without "Copy" / "(2)" in its name.
   The only remaining copy of anything is never moved. Nothing is deleted.
   Each batch has cleanup_log.csv listing what moved, why, and which copy was
   kept. Folders starting with "_" are not scanned, so cleaned files no longer
   appear to operators.

   Turn it off or undo it: Options > "Move duplicate copies to the _Cleanup
   folder automatically" and Options > "Restore last cleanup".
   Cleanup waits if a publish is in progress (it uses the same lock).

FILES CHANGED
   app\new_proof_scanner.py   (auto-match, one-click replace, cleanup options)
   app\hosted_management.py   (cleanup after each hosted check)
   app\proof_cleanup.py       (new)
   app\test_v221_cleanup.py   (new, 7 tests)
No workbook schema change. Customer_Control.json and Host_Configuration.json untouched.

VERIFICATION (cloud test host, disposable data)
   117 automated tests passed (110 existing + 7 new), 1 skipped as before.
   All 14 desktop GUI / smoke checks passed.
   Still to do: test on the real Windows host and a second encoding-room PC.
```

## WHAT_IS_NEW_V2_20.txt

```text
PROOF LIBRARY V2.20 — QA WORKFLOW & PERFORMANCE
==============================================

USER EXPERIENCE
- Read-only QA proof details: exact customer, item, size, status, approval date,
  evidence reference, and review due date. Opens the verified PDF separately.
- One-click QA action filters: Renewal required, Approval not documented,
  Upcoming (90 days), with detailed filters for documented/attention records.
- The desktop QA window adds the same renewal/approval-priority filter.
- Search results show a clear approval/renewal signal; no badge constitutes
  authorization to release a production order.
- More usable small-screen row actions, a sticky result header, and improved
  keyboard/table reading clarity.
- Protected management follow-up queues prioritize overdue customer outreach,
  renewal requirements, missing items and undocumented approval.
- Management can mark a follow-up Resolved ONLY after the proof is current and
  customer approval is documented. This never resets a proof age or deletes data.

PERFORMANCE AND SAFETY
- Coalesces frequent /revision polling checks from browser clients within 0.8s.
- Full search, details and PDF requests recheck the live registry immediately.
- PDF and individual proof details always force a fresh registry check to avoid
  serving a just-superseded proof from stale cache.
- Hosted proof publication and approval-record changes invalidate cache now.
- /health gives a minimal registry/host status for workstation diagnostics;
  it does not expose filesystem paths, customers, UPCs or administrator settings.
- Existing SQL-less workbook and customer-control JSON formats are unchanged.
- Historical recovery remains disabled. No old PDFs are reintroduced.

IMPORTANT
- PDF file age and an approval evidence reference are not independent proof
  of customer artwork correctness. Customer approval must be verified by staff.
- Live corporate Windows/SMB, HTTPS/firewall, printer and simultaneous-user
  behavior require onsite acceptance tests.
- This update never modifies registry files, approval records or customer PDFs.

UPDATER
- Use the separate V2.20 safe in-place updater for V2.19 installations.
- Close Proof Library first and run compatibility check before UPDATE.
- Copy the existing Host_Configuration.json and customer-control data only if
  doing a separate, brand-new installation; the updater preserves them in place.
```

## VERIFICATION_RESULTS.txt

```text
PROOF LIBRARY V2.20 — LOCAL VERIFICATION
=======================================

110/110 automated application regressions passed (final full-suite run,
95.655 seconds). The six dedicated V2.20 tests are included in that count.
Following the final desktop filter and follow-up-closeout refinements, the
16 targeted customer-control/workflow tests also passed.

Five desktop GUI checks passed under a simulated graphical environment:
- QA filter: all -> renewal -> approval undocumented -> all
- Original QA lookup/UPC copy smoke check
- Customer control draft/filter preservation
- Launcher workflow verification
- Integrated monitor/new proof publication (808 -> 809 fixture records)

Read-only QA, proof detail and mobile page layouts were rendered from actual
HTML/CSS, without a live network browser session. Mobile document width was
verified at 390px with no horizontal page overflow.

Bundled 808-record registry SHA-256:
51b91d27ba4e8335cd58864bab34ef72c3faf83dbf260457d58cc38f4fbd0dd7
This is identical to V2.19 and was not edited.

Updater tested separately against disposable V2.17, V2.18 and V2.19 folders.
The updater also rejected modified software and restored an injected failure.

LIMITATIONS: Windows live SMB permissions, connected multi-PC use, corporate
HTTPS trust, printers, and real order-level customer approval must be checked
onsite. These local tests do not certify artwork accuracy or compliance.
```

## OPTIMIZATION_V2_19.txt

```text
PROOF LIBRARY V2.19 — STABILITY & PERFORMANCE

UPGRADE (no data migration)
1. Close the previous launcher, server and desktop workspaces. Close Excel.
2. Back up the live workbook, its Customer_Control.json sidecar, and proof storage/revision archive using your normal IT backup process.
3. Extract the entire release into a NEW local directory. Retain your previous Host_Configuration.json locally, including the live workbook/root, approved LAN scope and hosted access/TLS settings. Do not share its password digest or TLS key. No changes to Job Manager.
4. Launch_Proof_Library.bat checks Python 3.10+ with Tk and loads bundled libraries. No separate package downloads. Run Verification & support > Full release checks.
5. Use live registry verification to confirm expected counts. Do NOT use restore bundled registry as an ordinary upgrade. Your current authoritative workbook and Customer_Control.json remain on the network; both are used in place.
6. Verify the workflow with disposable PDFs and a copy of the workbook and sidecar first. Check search and PDF integrity; add active item; test follow-up, customer approval, publication, revision, and current QA visibility. Confirm the history and backups. Then test both hosting modes from a second physical workstation, with IT-approved TLS/firewall configuration. Use the existing instructions in CUSTOMER_CONTROL_V2_18.txt and ROOM_HOST_SETUP.txt.

CHANGES
- Keep the bounded pending PDF fingerprint/extraction memo across registry changes when source and root are unchanged. Rebuild registry indices and re-evaluate eligibility. Changed files and forced verification invalidate/bypass cached information. Publication still rehashes and validates the actual file; cache never grants approval or overrides registry conflicts.
- Reuse shared strings within a single open XLSX, cache repeated dimension normalization, and avoid redundant stat/resolve calls. No new persisted cache or database.
- Hosted publication validation/lock errors retain the submitted approval date, reference and selected action. A new single-use confirmation token and explicit artwork confirmation are required before retry; all candidate and registry requirements are rechecked. If a newer review supersedes the form, return to the queue. If a save's state is uncertain, verify workbook and file before retrying.
- TLS handshakes run inside the existing bounded worker pool with a five-second timeout instead of blocking the accepting thread. Corporate TLS trust and firewall setup still required. Read-only QA mode unchanged; protected remote management still requires HTTPS.
- Customer control filtering is debounced and skips identical redraws; a selected item that remains visible keeps its unsaved draft when filtering (save before navigating away or manually refreshing). Clear a stale selection when it is no longer visible. Follow-up filters use one consistent date per query.
- Match active item sizes against the stored dimensions AND separate workbook units. Explicit inch/mm conflicts and unknown units on explicit-unit requests require review. No automatic unit conversion. Unitless input compares dimensions only; verify physical units and specifications. Coverage report also refuses an ambiguous duplicate Proof ID. Existing active-item keys and follow-up storage remain unchanged.
- Desktop PDF opening refuses pending master records, even in management search. Older reviewed PDFs remain available only for reference with renewal warnings. Customer approval, files within the two-year window, and exact replacement confirmation remain required for new publication. Historical duplicates are still excluded.

LIMITATIONS
Local tests use a supplied bundled workbook and temporary fixture PDFs, not the live Z: drive and not actual approvals. No speed guarantee for your SMB network; file traversal is still needed to detect new PDFs. The application's master workbook is not a replacement for customer approval evidence, production release controls or a complete active item list. No production files were touched. See VERIFICATION_RESULTS.txt for exact local results.
```

## PRIOR_V2_18_VERIFICATION.txt

```text
V2.18 CUSTOMER CONTROL CENTER — LOCAL VERIFICATION
88 existing automated regression cases passed (with synthetic approval metadata supplied to positive publication fixtures).
10 new customer-control tests passed. After subsequent link/export UI refinements, protected hosted control test and desktop smoke test were rerun successfully.
5 desktop test runs passed: integrated administrator, revision, publish during scan, launcher, customer control center.
Python 3.10 grammar parsed all first-party Python files; execution used Python 3.13 with bundled packages. Original bundled workbook SHA-256 unchanged: 51b91d27ba4e8335cd58864bab34ef72c3faf83dbf260457d58cc38f4fbd0dd7.
The real Z: drive, Microsoft Windows/SMB behavior, corporate HTTPS and access from second physical PC have NOT been tested. Full release checks also include GUI tests not rerun in this environment for V2.18. All tests use temporary fixture proofs or workbook copies; test approvals are synthetic. See CUSTOMER_CONTROL_V2_18.txt for onsite acceptance and operating procedure.
```

## CUSTOMER_CONTROL_V2_18.txt

```text
PROOF LIBRARY V2.18 — CUSTOMER CONTROL CENTER

PURPOSE
Keep current artwork and documented customer approval for new customers, new items, and reorders. Removed historical duplicates remain excluded. Do not restore the bundled registry over a working network registry.

START
1. Close Excel, the previous application and its hosted server. Back up the live master workbook, proof files, existing revision archives and any Customer_Control.json files.
2. Extract the whole ZIP to a new folder on the designated host. Python 3.10+ with Tk required; dependencies bundled. Copy your previous Host_Configuration.json locally if you are retaining existing hosting settings. Protect that configuration with IT permissions.
3. Run Launch_Proof_Library.bat. Use Verification & support > Full release checks. Check the live registry source and run an onsite pilot using a disposable copy first. Do not use Restore bundled registry unless intentionally resetting data.
4. Use Customer control center on the launcher, or Customer control from the administrator proof monitor. Hosted managers sign in and choose Customer control center in Proof Management. QA search remains read-only. Remote browser management still requires company-approved HTTPS and the existing LAN allowlist; the shared password is not per-user identity.

DAILY CUSTOMER WORKFLOW
- Add a new customer/item/label size to the active list as soon as an order requires proofing. Or import a CSV on the host desktop using Active_Items_Import_Template.csv. Use text UPCs to preserve zeros; exact customer/item/size matching only. Import adds unique combinations; it does not remove other items. Stop tracking inactive items explicitly; this never deletes a proof.
- Filter Action needed, Missing/new items, Renewal required, Upcoming renewals (next 90 days), Approval checks, Follow-up overdue, Active item list or All records. Search a customer or item. Open the registered PDF from the selected record; the existing safe PDF resolver verifies the path and available stored hash. A coverage match is not proof of file availability: run Full PDF link check and verify the artwork itself before production.
- For a missing proof or renewal, create the new PDF using your existing approved proof creation workflow; do not reuse rejected or removed documents. Save it under its customer folder with a new filename. Passive monitoring detects it.
- Track follow-up status (requested, prepared, sent, awaiting approval, approval received/publish pending, follow-up needed), assigned owner, next follow-up date, and notes. A progress status never approves a proof. Filter customer and export action CSV; hosted management can export follow-up history. Contact and customer approval remain manual.
- Once the exact PDF and its specifications are approved, select it in New proofs, review fields, and publish. Enter actual customer approval date and evidence reference (email subject, ticket or document ID). Keep supporting evidence in approved storage. Neither date nor evidence is guessed. The date must be on or after recorded PDF modification date, must not be in the future, and both dates must be less than two years old. If dates are inconsistent, verify them; do not artificially reset dates. Replacing a matching item archives the old PDF and historical row, preserving approval notes.
- For existing recent, reviewed PDFs with no recorded approval date, the administrator can select Document existing approval. This requires verifying the exact PDF/hash and entering the actual original approval date and evidence. Only the Notes cell is updated, after verified backup. It cannot change the PDF modification date or renew an older proof. Already documented approvals cannot be reset with this action; use new proof/revision workflow, or controlled administrator correction outside the app if necessary.
- Renewal dates follow the two-year anniversary of the earlier of recorded file modification and documented customer approval. Legacy records without documented approval remain marked Approval date not recorded, with date-based screening; they are not retroactively treated as approved. Review-before-encoding warnings appear in QA search; old files remain available for reference, not automatically removed or approved. No order-system release gate is implemented. Exactly two years is flagged conservatively. Missing/future/inconsistent dates need verification. Upcoming deadlines also include legacy files, which have a file-age screening date rather than documented approval.

DATA PROTECTION
- The master workbook remains authoritative. Existing bundled workbook is byte-for-byte unchanged. No historical recovery, auto publication, or file deletion was added.
- Approval date/evidence is structured text in the master Notes cell, appended to any previous note when documenting a legacy approval. Do not manually edit those records through an older version that might discard metadata. Previous revisions retain the old notes. The actual approval evidence document remains in customer-approved storage; a reference is recorded, not an attachment or proof of authenticity.
- Follow-up and active item tracking uses <master-stem>_Customer_Control.json beside the configured live workbook. Preserve it and its backups together with the workbook. No sidecar is created merely by viewing; it is created on first tracking update. Lock and optimistic revision checks prevent simultaneous tracker edits. If a stale lock remains, verify no administrator is writing before IT removes it. Previous state backups are stored beside the tracker. Do not copy a stale tracker over a newer one.
- The new approval record and existing publisher share the workbook .publish.lock. Close Excel when writing the registry. No separate scans or workbook replacement required. QA clients must not have write access to workbook, tracker, PDFs, app setup or private key. Browser management requires existing authenticated sessions and CSRF/origin checks.
- Registry rows and active item list rows are different tracking sources; if you track an already registered item, both may appear in control reports, with source shown. QA library still displays only the active reviewed master. A new proof automatically resolves the registry-match gap for an exact active customer/item/size, but approval and physical PDF still require verification. Tracking does not imply all customer items are known until you provide your production item list.

ONSITE ACCEPTANCE
- Verify registry count, source, existing fields and current/overdue proof visibility.
- Create a disposable test PDF; confirm publication refuses missing or invalid approval evidence/date. Verify registration, standard filename, QA refresh and backup. Replace it with a second test proof; verify old archive and active count.
- Import a small test active-item list; confirm missing/new and size mismatch flags, then publish a test proof and check the match. Save follow-up, refresh app, check persistence and export. Try concurrent changes from two management users; stale form should be rejected.
- Verify the app from two physical network PCs, read-only and management modes, trusted HTTPS, real file access and network locks. Confirm live production acceptance with QA and supervisors; no software test verifies customer artwork correctness by itself.
```

## CURRENT_CUSTOMER_WORKFLOW.txt

```text
CURRENT CUSTOMER PROOF CONTROL — V2.17
===================================
Policy: current and accurate encoding artwork, including reordered items.

New customers/items:
- Create a new proof based on current customer specifications.
- Place the PDF in that customer's folder under the monitored proof root.
- Keep it pending while the customer reviews it. Do not publish before approval.
- Confirm exact customer approval and specifications in Proof Management, then publish.

Reorders:
- Search the exact customer/item/size. A missing proof, ambiguous match, unavailable
  PDF, or unreliable date requires investigation before encoding.
- A proof aged two calendar years or more requires updated artwork and customer
  approval before encoding. This includes reorders. File modification date is the
  initial screening basis; it is not evidence of customer approval.
- Send the new proof to the customer. Upon approval, publish and Replace the correct
  existing proof. The previous revision is archived; QA receives the new record.

Coverage:
- Use the active item CSV template with a real roster of current production items.
- Check the current registry action list for new customer/item gaps, renewal, date
  issues, pending review, ambiguous matches, size issues and missing file links.
- Historical inventory-only records are excluded. Do not re-add old duplicates.

Limitations: no order-system gate, automated customer emails, approval attachment
storage or customer approval date tracking. Approval is an operator confirmation;
retain original customer correspondence separately. QA age warnings are advisory.
```

## PRIOR_V2_16_VERIFICATION.txt

```text
PROOF LIBRARY V2.16 — LOCAL VERIFICATION
81 prior regression tests and 6 coverage tests passed in the full suite. All 8 final coverage tests independently passed, including hosted authorization and retired-revision protection.
Desktop integrated admin, launcher and minimum layout smoke tests passed. No actual Windows or live Z: access.
Bundled workbook unchanged: 51b91d27ba4e8335cd58864bab34ef72c3faf83dbf260457d58cc38f4fbd0dd7
Python 3.10 grammar check passed.

FULL REGRESSION:
test_01_actual_master (test_release.ReleaseTests.test_01_actual_master) ... ok
test_02_preserved_original_data (test_release.ReleaseTests.test_02_preserved_original_data) ... ok
test_03_search_values_and_formulas (test_release.ReleaseTests.test_03_search_values_and_formulas) ... ok
test_04_customer_search_and_filters (test_release.ReleaseTests.test_04_customer_search_and_filters) ... ok
test_05_upc_and_leading_zero (test_release.ReleaseTests.test_05_upc_and_leading_zero) ... ok
test_06_label_size (test_release.ReleaseTests.test_06_label_size) ... ok
test_07_proof_id_and_multi_term (test_release.ReleaseTests.test_07_proof_id_and_multi_term) ... ok
test_08_historical_paths (test_release.ReleaseTests.test_08_historical_paths) ... ok
test_09_verified_pdf_open_target (test_release.ReleaseTests.test_09_verified_pdf_open_target) ... ok
test_10_changed_or_missing_pdf_blocked (test_release.ReleaseTests.test_10_changed_or_missing_pdf_blocked) ... ok
test_11_safe_historical_fallback (test_release.ReleaseTests.test_11_safe_historical_fallback) ... ok
test_12_duplicate_id_and_unsafe_path (test_release.ReleaseTests.test_12_duplicate_id_and_unsafe_path) ... ok
test_13_read_only_reload (test_release.ReleaseTests.test_13_read_only_reload) ... ok
test_14_missing_workbook (test_release.ReleaseTests.test_14_missing_workbook) ... ok
test_02_skip_master_and_historical (test_incremental.IncrementalTests.test_02_skip_master_and_historical) ... ok
test_03_new_and_publish (test_incremental.IncrementalTests.test_03_new_and_publish) ... ok
test_04_duplicates_and_conflicts (test_incremental.IncrementalTests.test_04_duplicates_and_conflicts) ... ok
test_05_revision_and_word_and_invalid (test_incremental.IncrementalTests.test_05_revision_and_word_and_invalid) ... ok
test_06_hints (test_incremental.IncrementalTests.test_06_hints) ... ok
test_07_no_unreviewed_write (test_incremental.IncrementalTests.test_07_no_unreviewed_write) ... ok
test_08_cancel (test_incremental.IncrementalTests.test_08_cancel) ... ok
test_01_alert_once (test_monitor.MonitorTests.test_01_alert_once) ... ok
test_02_conflicts_not_publish_alerts (test_monitor.MonitorTests.test_02_conflicts_not_publish_alerts) ... ok
test_03_scope_and_version (test_monitor.MonitorTests.test_03_scope_and_version) ... ok
test_04_report_signature_order_independent (test_monitor.MonitorTests.test_04_report_signature_order_independent) ... ok
test_05_passive_real_discovery_read_only (test_monitor.MonitorTests.test_05_passive_real_discovery_read_only) ... ok
test_06_lexical_paths (test_monitor.MonitorTests.test_06_lexical_paths) ... ok
test_07_no_print_dependency (test_monitor.MonitorTests.test_07_no_print_dependency) ... ok
test_01_private_dependencies (test_v26.V26Tests.test_01_private_dependencies) ... ok
test_02_stale_search_and_lock_retry (test_v26.V26Tests.test_02_stale_search_and_lock_retry) ... ok
test_configuration (test_web_host.WebHostTests.test_configuration) ... ok
test_host_publish_refresh_and_simultaneous_clients (test_web_host.WebHostTests.test_host_publish_refresh_and_simultaneous_clients) ... ok
test_actual_old_registry (test_registry_source.RegistrySourceTests.test_actual_old_registry) ... ok
test_completed_snapshot (test_registry_source.RegistrySourceTests.test_completed_snapshot) ... ok
test_config_preserves_network_settings (test_registry_source.RegistrySourceTests.test_config_preserves_network_settings) ... ok
test_one_visible_reports_real_count (test_registry_source.RegistrySourceTests.test_one_visible_reports_real_count) ... ok
test_changed_after_preview (test_bundled_restore.RestoreTests.test_changed_after_preview) ... ok
test_corrupt_existing_is_backed_up (test_bundled_restore.RestoreTests.test_corrupt_existing_is_backed_up) ... ok
test_missing_and_repeat (test_bundled_restore.RestoreTests.test_missing_and_repeat) ... ok
test_network_only_record_disclosed (test_bundled_restore.RestoreTests.test_network_only_record_disclosed) ... ok
test_publish_lock_and_excel_lock (test_bundled_restore.RestoreTests.test_publish_lock_and_excel_lock) ... ok
test_replace_backup_exact (test_bundled_restore.RestoreTests.test_replace_backup_exact) ... ok
test_already_canonical_file_not_removed (test_publish_naming.PublishNamingTests.test_already_canonical_file_not_removed) ... ok
test_changed_pdf_not_renamed (test_publish_naming.PublishNamingTests.test_changed_pdf_not_renamed) ... ok
test_collision_does_not_overwrite (test_publish_naming.PublishNamingTests.test_collision_does_not_overwrite) ... ok
test_failed_commit_rolls_back_name (test_publish_naming.PublishNamingTests.test_failed_commit_rolls_back_name) ... ok
test_locked_workbook_no_rename (test_publish_naming.PublishNamingTests.test_locked_workbook_no_rename) ... ok
test_name_date_registry_and_rescan (test_publish_naming.PublishNamingTests.test_name_date_registry_and_rescan) ... ok
test_old_file_locked_after_commit (test_publish_naming.PublishNamingTests.test_old_file_locked_after_commit) ... ok
test_failed_commit (test_revisions.RevisionTests.test_failed_commit) ... ok
test_keep_both (test_revisions.RevisionTests.test_keep_both) ... ok
test_locked_old_pdf (test_revisions.RevisionTests.test_locked_old_pdf) ... ok
test_locked_workbook (test_revisions.RevisionTests.test_locked_workbook) ... ok
test_not_same_item (test_revisions.RevisionTests.test_not_same_item) ... ok
test_replace (test_revisions.RevisionTests.test_replace) ... ok
test_stale_target (test_revisions.RevisionTests.test_stale_target) ... ok
test_wrong_target (test_revisions.RevisionTests.test_wrong_target) ... ok
test_allowlist (test_lan_setup.LANTests.test_allowlist) ... ok
test_approval_and_preserve_source (test_lan_setup.LANTests.test_approval_and_preserve_source) ... ok
test_local_readiness (test_lan_setup.LANTests.test_local_readiness) ... ok
test_private_configuration_only (test_lan_setup.LANTests.test_private_configuration_only) ... ok
test_private_interface_http (test_lan_setup.LANTests.test_private_interface_http) ... ok
test_auth_csrf_and_logout (test_hosted_management.HostedTests.test_auth_csrf_and_logout) ... ok
test_browser_publish_and_revision (test_hosted_management.HostedTests.test_browser_publish_and_revision) ... ok
test_cache_invalidation_and_force (test_hosted_management.HostedTests.test_cache_invalidation_and_force) ... ok
test_password_and_remote_https (test_hosted_management.HostedTests.test_password_and_remote_https) ... ok
test_readonly (test_hosted_management.HostedTests.test_readonly) ... ok
test_scan_failure_and_publish_lock (test_hosted_management.HostedTests.test_scan_failure_and_publish_lock) ... ok
test_session_expiry_and_login_limit (test_hosted_management.HostedTests.test_session_expiry_and_login_limit) ... ok
test_cached_search_not_stale_on_change (test_optimization.OptimizationTests.test_cached_search_not_stale_on_change) ... ok
test_pending_and_duplicate_do_not_get_open_button (test_optimization.OptimizationTests.test_pending_and_duplicate_do_not_get_open_button) ... ok
test_queue_change_revision_and_session_status (test_optimization.OptimizationTests.test_queue_change_revision_and_session_status) ... ok
test_search_sort_filters_and_pagination (test_optimization.OptimizationTests.test_search_sort_filters_and_pagination) ... ok
test_single_reader_fallback_and_hash_check (test_optimization.OptimizationTests.test_single_reader_fallback_and_hash_check) ... ok
test_browser_filters_and_warnings (test_proof_age.ProofAgeTests.test_browser_filters_and_warnings) ... ok
test_bundled_counts_and_export (test_proof_age.ProofAgeTests.test_bundled_counts_and_export) ... ok
test_calendar_boundary (test_proof_age.ProofAgeTests.test_calendar_boundary) ... ok
test_day_change_invalidates_browser_revision (test_proof_age.ProofAgeTests.test_day_change_invalidates_browser_revision) ... ok
test_report_auth_and_no_write (test_proof_age.ProofAgeTests.test_report_auth_and_no_write) ... ok
test_unapproved_and_csv_injection (test_proof_age.ProofAgeTests.test_unapproved_and_csv_injection) ... ok
test_unreliable_dates (test_proof_age.ProofAgeTests.test_unreliable_dates) ... ok
test_active_item_blocked (test_coverage.CoverageTests.test_active_item_blocked) ... ok
test_changed_history_blocked (test_coverage.CoverageTests.test_changed_history_blocked) ... ok
test_expected_items (test_coverage.CoverageTests.test_expected_items) ... ok
test_inventory_counts (test_coverage.CoverageTests.test_inventory_counts) ... ok
test_missing_link (test_coverage.CoverageTests.test_missing_link) ... ok
test_recovery_and_rescan (test_coverage.CoverageTests.test_recovery_and_rescan) ... ok

----------------------------------------------------------------------
Ran 87 tests in 92.969s

OK

FINAL COVERAGE:
test_active_item_blocked (test_coverage.CoverageTests.test_active_item_blocked) ... ok
test_changed_history_blocked (test_coverage.CoverageTests.test_changed_history_blocked) ... ok
test_expected_items (test_coverage.CoverageTests.test_expected_items) ... ok
test_hosted_recovery_authorization (test_coverage.CoverageTests.test_hosted_recovery_authorization) ... ok
test_inventory_counts (test_coverage.CoverageTests.test_inventory_counts) ... ok
test_missing_link (test_coverage.CoverageTests.test_missing_link) ... ok
test_recovery_and_rescan (test_coverage.CoverageTests.test_recovery_and_rescan) ... ok
test_retired_historical_id_never_recovers (test_coverage.CoverageTests.test_retired_historical_id_never_recovers) ... ok

----------------------------------------------------------------------
Ran 8 tests in 17.683s

OK

DESKTOP TESTS:
Integrated admin mode: initial search, background alert, review navigation, no repeat alert, draft preservation, publishing and automatic lookup refresh (809 records).
PASS: launcher routing, hidden tools, sequential commands, logs, QA return, failure stop and management cancellation.
Minimum window layout: primary QA and publish controls visible.
```

## ROOM_HOST_SETUP.txt

```text
PROOF LIBRARY V2.14 | PRIVATE ROOM HOSTING

This is the standalone Proof Library, not StarPort Job Manager. Run only one administrator/publisher for the shared master. QA browser clients are read-only, with no local Python, Z: drive mapping or separate app install required. The application does not silently change Windows Firewall, create public access, or modify the registry during network setup.

HOST CONFIGURATION (one time)
1. On the designated host, extract the entire ZIP to a local folder. Python 3.10+ with Tk is required. The launcher loads the bundled Python packages automatically. Close previous Proof Library/Job Manager proof-monitoring or publishing sessions and Excel.
2. Confirm the correct live workbook in Check / change shared registry source. The default is Z:\Proofs\_Proof_Registry\Proof_Registry.xlsx. If the host does not have Z: mapped, select the working UNC proof root and workbook instead. Use an account authorized to access that share and write the registry. Do not reinstall the bundled 808-proof snapshot over a working live master.
3. In the launcher expand Setup & access, then select Configure room network access. Select the actual room-facing Ethernet/Wi-Fi adapter. Windows adapter discovery suggests the IPv4 and CIDR; verify those values with IT, especially when VPNs or several interfaces are present. If detection fails, use ipconfig or IT-provided values. The displayed suggestions are not an automatic authorization. Enter comma-separated approved client CIDR(s) if users are on multiple subnets. Use port 8765 unless IT requires another; the UI validates address, ranges, port and local binding. Only private address ranges are accepted. Do not select a storage server's address unless this PC actually owns that address.
4. Check the approval box and save. Copy the firewall command to IT. IT can run it from elevated PowerShell if permitted. It allows inbound TCP on the specific local IP and port, only from the listed client CIDRs, on Domain/Private profiles. No rule is automatically installed and the firewall is not disabled. If the active profile is Public or corporate group policy prevents local rules, ask IT to provide an approved inbound rule instead of changing the profile or disabling protection. IT may also need to allow routing between VLANs. Old rules for previous host addresses should be reviewed and removed by IT when obsolete.
5. Start shared browser host + management. The server binds to exactly the selected private IPv4 and runs a direct HTTP readiness check before the management UI opens. Any bind/readiness error is shown in the launcher error/log. The management header shows the actual URL with Copy QA address. For example ONLY, if your host IP is 192.168.1.25, the URL is http://192.168.1.25:8765/. Use the displayed address, not this example and not 127.0.0.1 on another PC.
6. Keep that management window running on the host; minimizing is fine, closing it stops hosting. Host-only mode is available for read-only service without management via Launch_Proof_Library.bat --host-only, but it does not run the administrative monitor. Use the normal shared host + management mode for new proof notifications. For permanent use, IT should arrange a stable IP/reservation, an always-on approved host and an approved startup procedure. If using TLS, IT can configure tls_certificate and tls_private_key in Host_Configuration.json; distribution of trust and certificate/hostname matching remain IT tasks. The local HTTPS readiness check tests connectivity, not certificate trust.

CLIENT VERIFICATION (second PC required)
Open the displayed URL in Edge or Chrome. Confirm the reviewed count matches management, search a known customer/UPC, and open a PDF. PDF access and search are handled on the host; client drive mapping is not required. Registered and Reviewed proofs only. In read-only mode, the host does not offer remote publication. Management mode requires authorization, and remote management requires HTTPS. Neither mode serves arbitrary files. Browser access is restricted by source network, NOT individual user accounts. Without configured TLS, HTTP is unencrypted. Use only an IT-approved internal network for company proof data; do not port-forward or expose publicly. If individual identity/authentication or encryption is required, have IT provide those controls before deployment.

TROUBLESHOOT FROM A CLIENT
Open PowerShell and enter (replace HOST_IP and PORT with displayed values):
    Test-NetConnection -ComputerName HOST_IP -Port PORT
- TcpTestSucceeded=False: check that the server is still running, the address/port match the display, the host's IP has not changed, the correct firewall profile/rule is active and IT permits routing. The app's allowlist rejects unapproved clients. Ask IT to confirm the client machine's IPv4 is within an approved range.
- TCP passes but site does not load: check the app allowlist, proxy configuration, protocol (http vs https) and browser certificate trust. Do not disable security controls. Verify on the host using the exact same URL.
- Page loads but no proofs: check shared registry source and Reviewed count. Do not reinstall or rebuild the existing registry automatically.
- PDF cannot open: check the host's network proof-folder permissions and recorded path/hash. Client mapping is not required.
- Port occupied: close old server or choose an approved alternate port then update the firewall and bookmarks.
- Host address changes: reconfigure LAN, have IT update firewall scope, restart host and update bookmarks.

TO RETURN TO LOCAL-ONLY MODE
Close the host; edit Host_Configuration.json and set bind to 127.0.0.1, lan_approved to false and allowed_clients to []. Keep your proof_root/workbook and TLS configuration as applicable. Ask IT to remove the previously approved firewall rule if no longer needed. No proof or registry change is needed.

This release does not uninstall or change an already-installed StarPort Job Manager. If retiring the previously integrated pilot, stop its proof monitor/publisher and use the prior non-integrated Job Manager deployment/backup for that software independently; preserve its production database and configuration.

V2.14: after LAN configuration, choose Configure hosted access (QA / Management). Read-only is the default. Remote Proof Management additionally requires a trusted TLS certificate and key configured in the launcher; its credentials must never be sent over the network using HTTP. See START_HERE.txt for updated instructions. The host URL uses HTTPS when TLS is configured. For individual user accounts or audit attribution, use a future authenticated enterprise deployment.
```

## PREVIOUS_WORKFLOW_REFERENCE.txt

```text
PROOF LIBRARY V2.12 — STANDALONE ROOM HOST

This release is independent of StarPort Job Manager. It contains no Job Manager files. Do not install it into Job Manager. Stop any prior Proof Library host or integrated proof-publishing/monitoring session before starting the new host. No Job Manager installation is edited by this package.

QUICK START FOR AN ALREADY WORKING REGISTRY
1. Keep the current network master workbook — no reinstallation. Extract the ZIP into a new local folder on the host.
2. Launch Launch_Proof_Library.bat. Use Check / change shared registry source if your previous release used a custom workbook or UNC root.
3. Select Configure room network access. Choose the host PC’s Ethernet/private IPv4 address, confirm the applicable subnet(s), and save after IT approval. Copy the generated firewall command for IT. See ROOM_HOST_SETUP.txt.
4. Start shared browser host + management. The local readiness test runs automatically. Copy the exact QA URL displayed in the management window.
5. From a SECOND PC, enter that address in Edge/Chrome, search a known item, and open a PDF. Do not use localhost or 127.0.0.1 on the other PC.
6. Keep the host and management window running. Do not sleep the host. No additional Python installs are needed on browser clients.

EXISTING REVISION AND REGISTRY INSTRUCTIONS BELOW

UPGRADE: If your network registry is already correct, skip steps 4–7 (bundled replacement). Start management or the shared browser host normally. Do not reinstall the bundled snapshot just to upgrade the application.

NEW: REPLACE A PROOF FOR THE SAME ITEM (V2.11)

1. Put the revised PDF in its customer folder as a NEW, separate filename. Do not overwrite the existing PDF or reuse its Proof ID in the new filename. The monitor will discover a new independent content-based ID (or retain a valid unique ID).
2. In Proof Management, fill the reviewed customer, UPC/item, label size and type; open the PDF to verify it. Select Publish Selected Reviewed Proof.
3. If the same customer, exact item identifier and UPC/Non-UPC type match a Reviewed record, choose YES to replace it, NO to keep both, or Cancel. Matching ignores case and repeated spaces, but preserves leading zeros. Different sizes may be legitimate variants, so compare both sizes. If multiple matches exist, enter the exact old Proof ID shown in the selection dialog, or NEW to keep all versions.
4. Confirm the exact replacement. The new PDF receives its own Proof ID and standard filename. Only the selected active row is replaced, all unrelated master rows remain unchanged, and Proof Search updates. Both QA desktop and web lookup use the new active record after refresh; the old ID cannot be served by the web host. Copies already opened or printed cannot be recalled.
5. The previous PDF is saved under Z:\Proofs\_Superseded_Proofs\<old Proof ID>_<unique suffix>\. Its original full registry values, old/new IDs, timestamp and archived path are saved in the Proof Revisions worksheet. The active row count does not increase for replacements. No automatic permanent deletion. Restrict archive access with IT-managed network permissions if required.
6. The operation validates the original PDF against its recorded hash, backs up Excel, stages both PDFs, verifies the new workbook and then removes the old active filenames. If the old PDF is locked after a successful transaction, its original filename can remain with a warning, but it is excluded from active lookup and further discovery. Missing or changed old PDFs, ambiguous IDs, filename collisions or locked Excel block the replacement. If interrupted, review the warning and backups; do not remove files blindly. To recover a previous version, have an administrator reconcile the archived PDF and old record with the latest master; restoring an entire workbook backup may discard later changes. No one-click restore is provided in this release.

V2.10 introduced automatic naming when explicitly publishing a new reviewed proof. The PDF stays in its existing folder and receives Customer - Proof ID - YYYY-MM-DD.pdf, using the original file modification date. Unsafe filename characters in the customer name become underscores; the Excel customer value is unchanged. A valid existing ID is retained, otherwise discovery uses a content-based ID. The PDF contents and last-modified timestamp are preserved. Existing registered and historical PDFs are not renamed by normal new-proof publishing.

Publishing stages the verified workbook and a same-folder copy of the PDF, then commits the workbook pointing to the canonical name. Only after verifying the commit and the PDF does it remove the original filename. If the commit fails and the original is verified intact, it removes the staged copy. If a network interruption or file lock prevents safe cleanup, it reports the issue and retains the original or both copies for recovery. Close any PDF viewer locking the old file; never delete a retained copy until the new path and registry have been confirmed. No existing target is overwritten. The host requires permission to create, rename and remove files in customer folders as well as update Excel. Maintain backups and avoid editing/moving the same PDF or workbook externally during publication.

1. Close old Proof Library windows, hosted server, all other management sessions, and Excel on every workstation.
2. Extract this entire ZIP to a new folder. Python 3.10+ with Tk is required on the host. Bundled dependencies load automatically.
3. Use Configure room network access to set the approved host IPv4, port and client subnet(s), or retain your previous approved network/TLS settings. Default is localhost only until LAN setup is approved. Confirm the configured proof root and workbook path; the default is Z:\Proofs\_Proof_Registry\Proof_Registry.xlsx.
4. Double-click Launch_Proof_Library.bat. Choose "Use bundled completed registry — replace network copy".
5. Read the source/destination and record comparison. The bundled workbook is the actual completed 808-reviewed-record registry. The replacement is EXACT, not a merge. Network-only records (such as a newly published Excelta proof) and newer edits will not appear in the replacement; they remain in the timestamped backup. If you need to preserve them in the active master, cancel and reconcile first. No customer proof files are deleted or changed.
6. Type REPLACE to authorize. The installer checks for an active publishing lock and Excel owner files, verifies a backup and staged workbook, then replaces the network workbook. If the workbook changes during preview, it stops. The registry directory must already exist. Windows and SMB permissions apply.
7. Confirm the success message (808 Reviewed) and keep the backup. Use Check / change shared registry source to verify the path and counts.
8. Start shared browser host + management. Refresh the browser at http://127.0.0.1:8765/ (or your approved configured host address). The host should display 808 reviewed proofs at initialization. QA desktop and management use the same configured workbook.
9. Register new proofs via management. Future launches ALWAYS read the network master; they do not reinstall the bundled snapshot. Do not repeat the restore after adding new data unless you intentionally want to reset to the bundled snapshot.

Support: Verification & support > Full release checks. All V2.8 functions including branding, integrated monitoring, read-only QA search, browser hosting and direct XLSX publishing remain. For host/network details see ROOM_HOST_SETUP.txt. LAN access requires IT-approved configuration and firewall rules. No public exposure.
```

