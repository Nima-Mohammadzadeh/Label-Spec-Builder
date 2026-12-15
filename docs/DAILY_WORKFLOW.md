# Daily workflow

How the encoding team, QA, and proof administrators use Proof Library day to day. For installing and
hosting see [SETUP_AND_HOSTING.md](SETUP_AND_HOSTING.md).

- [Who does what](#who-does-what)
- [Find a proof (QA)](#find-a-proof-qa)
- [What the badges mean](#what-the-badges-mean)
- [Bring in a new proof](#bring-in-a-new-proof)
- [Publish a new version of an existing proof](#publish-a-new-version-of-an-existing-proof)
- [Duplicate copies and the _Cleanup folder](#duplicate-copies-and-the-_cleanup-folder)
- [Renewals and customer approvals](#renewals-and-customer-approvals)
- [Customer Control Center](#customer-control-center)
- [Coverage report](#coverage-report)
- [Working in the browser](#working-in-the-browser)

## Who does what

| Role | Uses | Can change data? |
| --- | --- | --- |
| **Encoding / QA operator** | QA Proof Search on the desktop, or the host URL in a browser | No. Read-only. |
| **Artwork team** | Saves new proof PDFs into the customer folders, with a PROOF INFO block | Only by adding files |
| **Proof administrator** | Proof Management (desktop) or `/manage` in the browser, Customer Control Center | Yes: publishes proofs and records approvals |

Only reviewed proofs are ever shown to QA. Pending, replaced, and abandoned proofs are hidden.

## Find a proof (QA)

**Desktop:** Launcher > **Open QA lookup**. **Browser:** open the host address (for example `http://192.168.1.25:8765/`).

1. Scan the UPC with a barcode scanner, or type a customer, item number, or label size. Leading zeros are kept.
   (Desktop: `Ctrl+F` jumps to search. Browser: `Ctrl+K`.)
2. If exactly one proof matches, **Enter** opens its PDF. Otherwise pick the right row; double-click opens it.
3. Check the details panel: customer, item, label size, status, approval date and reference, and review due date.
4. Use **Open PDF**. The app checks the live registry and the file's stored SHA-256 before opening, so you
   never get a proof that was just replaced or a file that has changed on disk.

Useful filters:

- **Review priority** (desktop) / action filters (browser): *Renewal required*, *Approval not documented*,
  *Due within 90 days*, *Approval documented*, *Needs review or verification*.
- **Artwork age**: *2+ years, review due*, *Under 2 years*, *Date needs verification*.
- **Clear** resets all filters.

If a proof is missing, ambiguous (several possible matches), or flagged, stop and ask a proof administrator
before encoding. Don't guess.

## What the badges mean

The rules come from the registry's *Date Last Modified* and any recorded customer approval:

| Badge | Meaning | What to do |
| --- | --- | --- |
| **Approval documented** | Reviewed, approval date and reference recorded, within two years | Use it |
| **Due within 30 / 90 days** | Renewal is coming up | Use it; administrator should start a renewal |
| **Approval not documented** | Older record with no recorded approval | Use with care; administrator can document the approval |
| **Renewal required** | At or past the two-year anniversary of the artwork date or the approval date, whichever is earlier | Request new artwork and customer approval before encoding (reorders too) |
| **Date needs verification** | Date is blank, invalid, or in the future | Administrator checks the record |
| **Pending review** | Not yet published | Not shown to QA |

Badges are advice. The app never blocks a production order and never proves the artwork is correct; staff
still check the artwork and the approval.

## Bring in a new proof

This is the normal path for a new customer, a new item, or a new label size.

1. **Artwork team** creates the proof with a **PROOF INFO** block in the artwork (see
   [PROOF_INFO_BLOCK.md](PROOF_INFO_BLOCK.md)) and saves the PDF in the customer's folder under the proof
   root, e.g. `Z:\Proofs\Acme Foods\`. Always a new file; never overwrite an existing proof. New customer
   folders are picked up automatically. Word files are listed as "Word only" until a PDF is saved next to them.
2. The proof goes to the customer through your normal process. It stays **pending** and invisible to QA.
3. **Administrator** opens Launcher > **Open management** (or `/manage` in the browser). The **New proofs**
   monitor checks the folders automatically (*Monitor automatically*) or on demand (**Scan Now**).
4. Select the new file. If it has a PROOF INFO block, you'll see *PROOF INFO block read* and the customer,
   type, UPC / item, description, and label size are filled in. Check every value against the PDF
   (**Open Selected File**).
5. When the customer has approved it, click **Publish Selected Reviewed Proof**. Confirm the approval and
   enter the **customer approval date** (YYYY-MM-DD) and **evidence reference** (email subject, ticket, or
   document ID). Both are pre-filled from the PROOF INFO block if present, but you still confirm them.
6. The app then, in one locked step: makes a timestamped backup of the workbook, renames the PDF to the
   standard name `<Customer> - <Proof ID> - <date>.pdf`, adds the registry row, and refreshes QA.

The app refuses to publish if: the approval date is missing, in the future, or earlier than the PDF's
modification date; the proof or approval is two years old or more; the evidence reference is empty; the same
PDF content is already registered; or Excel or another publisher has the workbook open.

Keep the actual customer approval email or document in your approved storage. The app records a reference,
not the evidence itself.

## Publish a new version of an existing proof

When artwork changes or a proof is renewed, publish the new PDF as a **replacement**:

- **Automatic match (V2.21+):** if the new file's name, its PROOF INFO `Replaces Proof ID`, or the UPC / item
  number in it matches exactly one active proof for that customer, the monitor marks it
  **Updated version of PF-...** and fills in the fields from the existing proof. Check and publish once.
- **Manual:** if nothing or more than one proof could match, the app doesn't guess. Choose the proof to replace
  yourself during review.

On publish, the old PDF is moved to `_Superseded_Proofs\<old Proof ID>_<id>\` and its registry row is kept on
the *Proof Revisions* sheet with the replacement Proof ID. Only the new proof remains in the customer folder
and in QA. A PDF can't replace itself, and the same bytes can't be republished as a new proof.

## Duplicate copies and the _Cleanup folder

From V2.21, after each scan the monitor (or the hosted manager) tidies the customer folders so operators see
only the right file:

- A file is moved only when **another verified copy of the exact same bytes is kept**: the registered proof,
  its superseded archive, or (for identical new files in one folder) the copy without "Copy" or "(2)" in its name.
- The last remaining copy of anything is never moved. **Nothing is deleted.**
- Moved files go to `<proof root>\_Cleanup\<date_time>\<original folder path>`, with a `cleanup_log.csv`
  listing what moved, why, and which copy was kept.

Turn it off or undo it from **Proof Management > Options**: *Move duplicate copies to the _Cleanup folder
automatically* and **Restore last cleanup**. Cleanup waits for any publish in progress.

## Renewals and customer approvals

- **Renewal:** proofs are due two years after the earlier of the artwork date and the documented approval date.
  Create a new proof, get customer approval, then publish it as a replacement (above). Don't change file dates
  to make a proof look newer.
- **Document an existing approval:** for a recent reviewed proof with no recorded approval, use
  **Document existing approval** in the Customer Control Center. You verify the exact PDF and enter the real
  original approval date and evidence. Only the Notes cell is updated, after a backup. It can't renew an old proof
  or overwrite an approval that's already recorded.
- **Age review export:** QA Proof Search > **Export age review** (administrators) writes a CSV of due and
  unknown-date proofs. When opening it in Excel, import the UPC column as text to keep leading zeros.

## Customer Control Center

Launcher > **Customer control center**, the *Customer control* button in the New proofs monitor, or
*Customer control center* in browser management. It tracks the work of keeping every active item covered
by a current, approved proof.

1. **Build the active item list.** Add a customer / item / label size when an order needs a proof, or import
   a CSV on the host desktop using `Active_Items_Import_Template.csv` (columns: `Customer`,
   `UPC / Item Number`, `Label Size`; keep UPCs as text). Import only adds; use **Stop tracking item** to
   remove one (this never deletes a proof).
2. **Pick a view:** *Action needed*, *Renewal required*, *Missing / new items*, *Upcoming renewals*,
   *Approval checks*, *Follow-up overdue*, *Active item list*, or *All records*. Search by customer or item.
3. **Track follow-up** for each record: status (*To do*, *Proof requested*, *Proof prepared*,
   *Sent to customer*, *Awaiting approval*, *Approval received - publish pending*, *Follow-up needed*,
   *Resolved*), owner, next follow-up date, and notes. **Save follow-up**.
4. **Resolved** is only allowed when the proof is current and the approval is documented.
5. Publishing a matching proof closes the "missing" gap automatically for an exact customer / item / size.

Tracking is saved in `<registry name>_Customer_Control.json` next to the live workbook, with backups beside
it. It's created on the first save. Back it up with the workbook. A follow-up status never approves a proof,
and the app never emails customers.

## Coverage report

Launcher > Verification & support > **Current proof coverage report**. Pick your active item CSV (same
format as the import template), or Cancel to audit the registry alone. The report lists new customers or
items needing a proof, renewals, date problems, size mismatches, multiple matches, and pending reviews.
Browser management can export the current registry action list (`/manage/coverage.csv`).

A "missing" result means the item isn't registered, not that no PDF exists anywhere. Check the folders before
creating a new proof.

## Working in the browser

| Page | Who | What |
| --- | --- | --- |
| `/` | Everyone on an approved PC | Search, filters, proof details, open PDF. Read-only. |
| `/proof/<Proof ID>` | Everyone | Details for one proof |
| `/manage` | Administrators (management mode, password, HTTPS from other PCs) | New proofs queue, review and publish, Customer Control Center, exports |
| `/health` | Anyone allowed | Host status and version, for troubleshooting |

Browser management works like the desktop: review, then publish with approval date and reference. The queue
refreshes itself every 15 seconds but never refreshes a form you're filling in. Unsubmitted edits aren't saved,
and sessions end after 30 minutes idle. **Check for new files** asks the host's monitor to scan immediately.
