PROOF LIBRARY V2.26.0 - SAFE OFFLINE IN-PLACE UPDATER
=====================================================

Updates an existing standalone Proof Library installation in place.
Supported EXACT previous releases: V2.17, V2.18, V2.19, V2.20, V2.22.0, V2.22.1, V2.23.0, V2.24.0, V2.24.1, V2.25.0.
Target release: V2.26.0 (includes V2.21 to V2.25). See WHAT_IS_NEW_V2_26.txt and WHAT_IS_NEW_V2_25.txt first, then WHAT_IS_NEW_V2_24_1.txt,
WHAT_IS_NEW_V2_24.txt,
WHAT_IS_NEW_V2_23.txt, WHAT_IS_NEW_V2_22_1.txt, WHAT_IS_NEW_V2_22.txt and WHAT_IS_NEW_V2_21.txt.

IMPORTANT: TEST FIRST
1. Close Proof Library, management, background monitoring and the hosted server.
2. Back up the current application folder and live registry/customer files separately.
3. Extract this UPDATER ZIP to a new, separate local folder. DO NOT extract it
   into or on top of the installed Proof Library application.
4. Run Check_Update_Compatibility.bat and select your existing app folder.
   It lists the files it would change and changes nothing.
5. Run Run_Proof_Library_Updater.bat, choose the SAME folder, check the paths
   and type UPDATE when prompted.
6. Start Proof Library normally. The launcher header and window title should
   now show V2.26.0, and http://<host>:<port>/health reports "version": "2.26.0".
   The host's home page is now the one-page workspace (docs\ONE_PAGE_WORKSPACE.md).
7. Verify QA search and Proof Management from the host and a second PC.

AUTOMATIC SAFETY (unchanged from V2.20)
- Verifies each installed software file against version-specific SHA-256 hashes.
- Verifies every payload file BEFORE modifying the installation.
- Refuses a hand-edited, unrecognised or running installation.
- Creates a verified rollback backup in Update_Backups.
- Replaces ONLY files in the update manifest; never touches proof PDFs, the
  Excel registry, Customer_Control.json or Host_Configuration.json.
- Restores the original software automatically if the update fails.
- Rollback_Last_Update.bat restores the previous software files only.

NEW IN THIS UPDATER
- Detects the version from app\version.py (V2.22 and later) as well as the
  launcher title (V2.17 to V2.20).
- May add the artwork-team guides under docs\.
- May add the blank proof template under templates\.
- V2.26.0 also updates an installation already at V2.22.0, V2.22.1, V2.23.0, V2.24.0, V2.24.1 or V2.25.0.
- Adds the Label Spec Builder (app\assets\label_spec_builder.html and
  label_spec_bridge.js, app\label_specs.py). The shared host saves specs in
  <proof root>\_Label_Specs; see docs\LABEL_SPEC_BUILDER.md.
- V2.24.0: the builder sends finished proofs to the library. They wait in
  <proof root>\_Proofs_On_Hold (hidden from QA) until an administrator
  records the customer approval and publishes them. Replaces the proof
  template (adds Production Notes). See docs\PROOFS_ON_HOLD.md.
- V2.24.1: only the customer approval date is asked for; the approval
  reference is gone from the proof, the builder and every approval form.

AFTER UPDATING
- New behaviour on the share: duplicate PDF copies are moved (never deleted) to
  <proof folder>\_Cleanup\<date_time>\ with cleanup_log.csv. Turn it off or
  undo it under Options in the Proof Monitor.
- Give the artwork team docs\PROOF_INFO_BLOCK.md.
