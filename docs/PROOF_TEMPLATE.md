# Printing & Encoding Proof and Proof Builder

`templates/Proof_Template.pdf` is the standard two-page customer proof.

* **Page 1, Proof:** label snippet, job details, print & encoding
  specifications, first-tag EPC, and customer approval (Approved / Approved
  with changes / Not approved, changes requested, approved by, date, signature).
  A small internal section holds Item Type and Replaces Proof ID for Proof
  Library. (V2.24.1 removed the approval email / ticket; the approval date is
  what is recorded.)
* **Page 2, Encoding Breakdown:** EPC in hex, tag URI, GS1 key, a coloured bit
  map, a bit-field table (field, bits, binary, value, meaning) and the first
  five tags in the order, across the full page width, then Production Notes
  (V2.24) for special instructions needed to finish the job.

The PDF stays fillable, so the customer can approve and sign it in Acrobat.

## Making a proof with the Proof Builder (recommended)

1. Launcher > **Proof builder**.
2. Fill in the job details and print specifications.
3. Encoding: paste the first tag's **EPC hex**, or pick the scheme and enter the
   UPC / GTIN / ID, company prefix digits, filter and starting serial. Click
   **Preview breakdown** to check it. (For SGTIN-96 the UPC from Job details is
   used when the identifier is blank.)
4. Choose the label snippet (JPEG, PNG or PDF).
5. **Build proof PDF…** and save it. Send it to the customer.

The encoding comes from `app/epc_engine.py` (SGTIN-96, SSCC-96, USDOD-96,
GRAI-96, GRAI-170, GIAI-96, GIAI-202). `app/encoding_breakdown.py` lays the
result out as proof rows; change the engine there, not in the builder.

## Making a proof by hand in Acrobat

Open the template, **Save As** a new file, click the label box to add the
label snippet, and fill the fields. The Encoding Breakdown table can be typed in, but
the Proof Builder fills it for you.

## What Proof Library reads

When the approved proof is saved in the customer's folder, the Proof Monitor
reads these fields and marks the file "Proof form fields read":

| Field on the sheet | Fills in | Notes |
| --- | --- | --- |
| Customer | Customer | Use the name as it appears in Proof Library |
| Part Description | Description | |
| Item Number / UPC | UPC / Item | A UPC is 8 to 14 digits; spaces and dashes are removed |
| Label Size | Label size | Actual printed size, e.g. `4 x 6 in`, `4" x 6"`, `101.6 x 152.4 mm` |
| Item Type (internal) | Type | `UPC` or `Non-UPC`. Left blank, a valid UPC sets UPC |
| Replaces Proof ID (internal) | Replaces | Proof ID this proof updates. Blank for a new item |
| Date Approved | Approval date | mm/dd/yyyy |
| Approval Email / Ticket (internal, older proofs only) | Approval reference | Still read from proofs made before V2.24.1 |
| Approved By | Approval reference | "Signed proof, approved by ..." when the email / ticket is blank |
| Proof ID (header) | Proof ID | V2.24: a PF-... ID assigned by Proof Library is kept when the file name has no ID. Anything else (such as a date) is ignored |

The operator still checks every value and confirms the customer approval
before publishing.

## Rules

1. **Do not flatten** the proof or "Print to PDF" it: the app reads the fields.
2. **Do not rename fields.** Add your own fields with new names if needed.
3. One proof per PDF.

Older proofs with a text `PROOF INFO` block ([PROOF_INFO_BLOCK.md](PROOF_INFO_BLOCK.md))
are still read.

## Rebuilding the template

`python3 tools/build_proof_template.py` (developer PC with reportlab and pypdf).
