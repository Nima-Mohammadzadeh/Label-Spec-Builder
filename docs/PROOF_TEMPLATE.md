# Printing & Encoding Proof template (fillable PDF)

`templates/Proof_Template.pdf` is the standard proof sheet for every new
customer proof. It has the same layout as the Word proof (Proof V3): label
photo and encoding / scanning photos on the left, proof details on the right,
customer approval at the bottom. Proof Library V2.22.1 and later reads the
form fields directly, so the PDF does **not** need to be flattened or printed
to PDF.

## Making a new proof

1. Open `Proof_Template.pdf` in Adobe Acrobat and **Save As** a new file
   (keep the blank template unchanged).
2. Click each photo box to add a picture or PDF:
   *Actual Printed Label*, then the two *Encoding & Scanning Confirmation*
   photos (for example the caliper measurements).
3. Fill in the proof details. The light blue boxes are fields.
4. Fill the small **For Proof Library (internal)** fields when they apply.
5. Send the PDF to the customer. When it comes back approved, make sure
   **Approved By** and **Date Approved** are filled (the customer can also
   sign in the Signature field), then save the final PDF in the customer's
   folder under the proof root. The Proof Monitor picks it up.

## What Proof Library reads

| Field on the sheet | Fills in | Notes |
| --- | --- | --- |
| Customer | Customer | Use the name as it appears in Proof Library |
| Part Description | Description | |
| Item Number / UPC | UPC / Item | A UPC is 8 to 14 digits; spaces and dashes are removed |
| Label Size | Label size | Actual printed size, e.g. `4 x 6 in`, `4" x 6"`, `101.6 x 152.4 mm` |
| Item Type (internal) | Type | `UPC` or `Non-UPC`. Left blank, a valid UPC number sets UPC |
| Replaces Proof ID (internal) | Replaces | Proof ID this proof updates, e.g. `PF-1A2B3C4D5E6F7A8B`. Blank for a new item |
| Date Approved | Approval date | Acrobat formats it as mm/dd/yyyy |
| Approval Email / Ticket (internal) | Approval reference | |
| Approved By | Approval reference | Used as "Signed proof, approved by ..." when the Approval Email / Ticket is blank |

The other fields (Proof ID, PO, Inlay, Barcode Type, Encoding Scheme, Font Type
and Size, Human Readable, Print, Printer Speed, Printer Darkness, Starting
Serial, Rewind Orientation) stay on the proof for the customer and the
encoding room; the app does not import them.

The Proof Monitor marks the file "Proof form fields read" and pre-fills the
review. The operator still checks every value and confirms the customer
approval before publishing.

## Rules that make it work

1. **Keep the fields.** Do not flatten the form or "Print to PDF" the final
   proof: that turns the fields into plain text the app cannot match.
2. **Do not rename fields.** The app finds them by name. To add your own fields,
   give them new names.
3. One proof per PDF.

Older proofs that use the text `PROOF INFO` block (see
[PROOF_INFO_BLOCK.md](PROOF_INFO_BLOCK.md)) are still read. When a PDF has the
template's fields, the fields are used.

## Rebuilding the template

`python3 tools/build_proof_template.py` regenerates the PDF (needs reportlab
and pypdf on the developer PC, not on the Proof Library host).
