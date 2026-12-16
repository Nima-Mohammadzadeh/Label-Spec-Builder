# Daily workflow

How the encoding team, QA, and proof administrators use Proof Library day to day (V2.28.0). For installing and
hosting see [SETUP_AND_HOSTING.md](SETUP_AND_HOSTING.md).

- [Who does what](#who-does-what)
- [Find a proof (QA)](#find-a-proof-qa)
- [What the badges mean](#what-the-badges-mean)
- [Make a new proof](#make-a-new-proof)
- [Publish a proof on hold](#publish-a-proof-on-hold)
- [Publish a PDF dropped into a customer folder](#publish-a-pdf-dropped-into-a-customer-folder)
- [Replacing an existing proof](#replacing-an-existing-proof)
- [Duplicate copies and the _Cleanup folder](#duplicate-copies-and-the-_cleanup-folder)
- [Renewals and customer approvals](#renewals-and-customer-approvals)
- [Customer Control Center](#customer-control-center)
- [Reports](#reports)

## Who does what

| Role | Uses | Can change data? |
| --- | --- | --- |
| **Encoding / QA operator** | **Find a proof** in the browser workspace, or QA Proof Search on the desktop | No. Read-only. |
| **Proof maker / artwork team** | **Build a proof** (Label Spec Builder), the desktop Proof Builder, or Acrobat with the proof template | Saves specs and sends proofs to *on hold*; can't publish |
| **Proof administrator** | Admin tabs in the workspace (signed in), or Proof Management on the host desktop | Yes: publishes proofs and records approvals |

Only reviewed, published proofs are ever shown to QA. Proofs on hold, pending PDFs, replaced and abandoned
proofs are hidden.

## Find a proof (QA)

**Browser:** open the host address (for example `http://192.168.1.25:8765/`) and use the **Find a proof** tab.
**Desktop:** Launcher > right-click > **Find a proof (QA search)**.

1. Scan the UPC with a barcode scanner, or type a customer, item number, or label size. Leading zeros are kept.
   (Browser: `Ctrl+K` focuses search. Desktop: `Ctrl+F`.)
2. Click a result. Its details open beside the list: customer, item, label size, status, **customer approval
   date**, and next review date. On the desktop, **Enter** opens the PDF when exactly one proof matches.
3. Use **Open verified PDF**. The app rechecks the live registry and the file's stored SHA-256 before opening,
   so you never get a proof that was just replaced or a file that changed on disk.
4. Need new artwork for this item? **Build a new proof from this one** opens the Spec Builder with the customer,
   item, size and printer settings filled in, and the new proof set to replace this one.

Useful filters: the action filters (*Renewal required*, *Approval not documented*, *Due within 90 days*,
*Approval documented*, *Needs review or verification*) and **Artwork age** (*2+ years, review due*,
*Under 2 years*, *Date needs verification*). **Clear** resets them.

If a proof is missing, ambiguous, or flagged, stop and ask a proof administrator before encoding. Don't guess.

## What the badges mean

The rules use the registry's *Date Last Modified* and the recorded customer approval date:

| Badge | Meaning | What to do |
| --- | --- | --- |
| **Approval documented** | Reviewed, approval date recorded, within two years | Use it |
| **Due within 30 / 90 days** | Renewal is coming up | Use it; administrator should start a renewal |
| **Approval not documented** | Older record with no recorded approval date | Use with care; administrator can document the approval |
| **Renewal required** | At or past the two-year anniversary of the artwork date or approval date, whichever is earlier | Get new artwork and customer approval before encoding (reorders too) |
| **Date needs verification** | Date is blank, invalid, or in the future | Administrator checks the record |

Badges are advice. The app never blocks a production order and never proves the artwork is correct; staff
still check the artwork and the approval.

## Make a new proof

There are two ways. Use the first one whenever you can.

### A. Label Spec Builder, sent to the library (recommended)

Details: [LABEL_SPEC_BUILDER.md](LABEL_SPEC_BUILDER.md) and [PROOFS_ON_HOLD.md](PROOFS_ON_HOLD.md).

1. In the workspace, open **Build a proof** (or **Build a new proof from this one** from a proof's details).
2. Lay out the label: size, what prints, barcode, EPC scheme and serials. Click any item on the label to change
   its text, font, size, style or exact position in the **Edit item** panel (V2.26).
3. On **Review and proof**, fill the **Proof Library** section: Replaces Proof ID (use **Find the current proof
   for this item**), printer settings, item type. The builder lists anything still missing and won't send until
   the required fields are done.
4. **Send to Proof Library.** The host saves the spec, gives the proof its Proof ID, puts it **on hold** in
   `_Proofs_On_Hold\<Proof ID>\`, and downloads the PDF for you to send to the customer.
5. Customer wants a change? Fix it and **Send updated proof**. The Proof ID stays the same.

Sending only works from the host's workspace, not from the launcher's local copy of the builder.

### B. Desktop Proof Builder or Acrobat

Details: [PROOF_TEMPLATE.md](PROOF_TEMPLATE.md).

1. Launcher > **Proof builder**. Enter the job and print details, paste the first tag's EPC or encode it from
   the UPC, pick the label snippet, and **Build proof PDF**. (Or fill `templates\Proof_Template.pdf` in Acrobat.)
2. Send it to the customer. Don't flatten or "Print to PDF" it; the app reads its form fields.
3. When it's approved, save the PDF into the customer's folder under the proof root, then publish it as in
   [Publish a PDF dropped into a customer folder](#publish-a-pdf-dropped-into-a-customer-folder).

## Publish a proof on hold

When the customer approves a proof that's on hold:

- **Browser:** sign in, open the **Proofs on hold** tab.
- **Desktop:** right-click > Proofs on hold and new PDFs (Proof Management) > Proof Monitor > **Proofs on hold**.

Select the proof, check its PDF, then **Approve and publish**: enter the **customer approval date** (and who
approved, optional), tick the confirmation, and publish. In one step the app writes the approval onto the
proof, publishes it to QA, and, if it has a Replaces Proof ID, replaces that proof and archives the old PDF in
`_Superseded_Proofs`. On the desktop you can publish the customer's **signed copy** instead, as long as it shows
the same Proof ID. **Take off hold** drops a proof the customer doesn't want; its files stay in the hold folder.

## Publish a PDF dropped into a customer folder

For proofs that didn't come through *on hold* (Proof Builder, Acrobat, older artwork):

1. Save the approved PDF as a **new file** in the customer's folder, e.g. `Z:\Proofs\Acme Foods\`. Never
   overwrite an existing proof. New customer folders are picked up automatically; Word files show as
   "Word only" until a PDF is saved next to them.
2. Open the **New PDFs** tab (browser, signed in) or right-click > Proofs on hold and new PDFs (Proof Management) > Proof Monitor. The monitor checks
   automatically, or click **Scan Now** / **Check for new files**.
3. Select the file. The app pre-fills the customer, type, UPC / item, description and label size from the proof
   template's form fields (*Proof form fields read*) or a PROOF INFO text block (*PROOF INFO block read*). A
   Proof ID printed by the builder is kept. Check every value against the PDF.
4. **Publish Selected Reviewed Proof**, enter the customer approval date, and confirm.
5. The app then, in one locked step: makes a timestamped backup of the workbook, renames the PDF to
   `<Customer> - <Proof ID> - <date>.pdf`, adds the registry row, and refreshes QA.

Publishing is refused if the approval date is missing, in the future, or earlier than the proof's date; the
proof or approval is two years old or more; the same PDF content is already registered; or Excel or another
publisher has the workbook open. Keep the customer's approval (email or signed proof) in your approved storage;
the app records the date, not the evidence.

## Replacing an existing proof

A new version always **replaces** the old proof, so QA only ever sees one:

- **From on hold:** the proof's Replaces Proof ID decides it.
- **From a customer folder:** if the form fields' Replaces Proof ID, the file name, or the UPC / item number
  matches exactly one active proof for that customer, the monitor marks it **Updated version of PF-...** and
  fills in the rest from the existing proof. If nothing or several proofs could match, the app doesn't guess;
  pick the proof to replace yourself.

On publish, the old PDF moves to `_Superseded_Proofs\` and its registry row is kept on the *Proof Revisions*
sheet. A PDF can't replace itself, and the same bytes can't be republished as a new proof.

## Duplicate copies and the _Cleanup folder

After each scan the monitor (or the host's manager) moves redundant copies out of the customer folders:

- A file is moved only when **another verified copy of the exact same bytes is kept**. The last copy of anything
  is never moved, and **nothing is deleted**.
- Moved files go to `<proof root>\_Cleanup\<date_time>\<original folder path>`, with a `cleanup_log.csv`.

Turn it off or undo it from **Proof Monitor > Options**: *Move duplicate copies to the _Cleanup folder
automatically* and **Restore last cleanup**.

## Renewals and customer approvals

- **Renewal:** proofs are due two years after the earlier of the artwork date and the approval date. Make a new
  proof that replaces the old one (start from the old proof's details page). Don't change file dates.
- **Document an existing approval:** for a recent reviewed proof with no recorded approval, use
  **Document existing approval** in the Customer Control Center. Verify the exact PDF and enter the real original
  approval date. Only the Notes cell is updated, after a backup. It can't renew an old proof or overwrite an
  approval that's already recorded.
- Since V2.24.1 the app asks for the **approval date only**. Approval references recorded by older versions are kept.

## Customer Control Center

The **Follow-ups** tab (browser, signed in), Launcher > **Customer control center**, or *Customer control* in the
Proof Monitor. It tracks keeping every active item covered by a current, approved proof.

1. **Build the active item list.** Add a customer / item / label size when an order needs a proof, or import a
   CSV on the host desktop using `Active_Items_Import_Template.csv` (columns `Customer`, `UPC / Item Number`,
   `Label Size`; keep UPCs as text). Import only adds; **Stop tracking item** removes one without deleting a proof.
2. **Pick a view:** *Action needed*, *Renewal required*, *Missing / new items*, *Upcoming renewals*,
   *Approval checks*, *Follow-up overdue*, *Active item list*, or *All records*.
3. **Track follow-up**: status (*To do*, *Proof requested*, *Proof prepared*, *Sent to customer*,
   *Awaiting approval*, *Approval received - publish pending*, *Follow-up needed*, *Resolved*), owner,
   next follow-up date, notes. **Save follow-up**.
4. **Resolved** is only allowed once the proof is current and its approval is documented.

Tracking is saved in `<registry name>_Customer_Control.json` next to the live workbook; back it up with the
workbook. A follow-up status never approves a proof, and the app never emails customers.

## Reports

- **Reports** tab (browser, signed in): CSV downloads for artwork age, coverage, customer actions, and
  follow-up history.
- Launcher > right-click > Checks & support > **Current proof coverage report**: compares the registry with your active
  item CSV, or audits the registry alone if you cancel the file picker.
- QA Proof Search (desktop) > **Export age review**.

When opening a CSV in Excel, import the UPC column as text to keep leading zeros. A "missing" result means the
item isn't registered, not that no PDF exists anywhere; check the folders before making a new proof.
