# PROOF INFO block (for the artwork team)

Add this block to every proof you send to the customer folders.
Proofs made from the fillable template (PROOF_TEMPLATE.md) do not need it. When the PDF
lands, Proof Library reads it and fills in the review for the operator.
The operator still checks every value and confirms the customer approval.

## Copy this into the artwork template

```
PROOF INFO
Customer: Acme Foods
Type: UPC
UPC / Item Number: 012345678905
Item Description: Peanut Butter 16 oz
Label Size: 4 x 6 in
Replaces Proof ID:
Approval Date: 2026-12-10
Approval Reference: Email from buyer 12/10
```

Put it outside the printed label area (slug or info panel) so it never prints
on the label itself.

## The fields

| Label | What to enter | Notes |
| --- | --- | --- |
| `Customer:` | Customer name as used in Proof Library | |
| `Type:` | `UPC` or `Non-UPC` | `UPC` requires an 8 to 14 digit number |
| `UPC / Item Number:` | The UPC, or the item / part number | Spaces and dashes in a UPC are removed |
| `Item Description:` | Short description | |
| `Label Size:` | Actual printed label size, e.g. `4 x 6 in`, `4" x 6"`, `101.6 x 152.4 mm` | Not the PDF page size |
| `Replaces Proof ID:` | Proof ID this proof updates, e.g. `PF-1A2B3C4D5E6F7A8B` | Leave blank for a new item |
| `Approval Date:` | Date the customer approved this proof, `YYYY-MM-DD` only | Pre-fills the approval prompt |
| `Approval Reference:` | Approval email subject, ticket or document | Pre-fills the approval prompt |

Any field can be left blank. Write `N/A` or leave it empty if it does not apply.

## Rules that make it work

1. **Keep the block as live text.** Do not convert it to outlines and do not
   rasterise it, or the app cannot read it.
2. **Start with the heading `PROOF INFO`.** Without the heading the app only
   trusts the UPC / Item Number, Replaces and Approval lines.
3. **One value per label.** If a label appears twice with different values, the
   app ignores it rather than guess.
4. **Each label ends with a colon**, exactly as written above.

## What the operator sees

The Proof Monitor marks the file "PROOF INFO block read" and pre-fills the
customer, type, item, size and description. If `Replaces Proof ID` names an
active proof in the same customer folder, the file is shown as an update and
publishing replaces the old proof (the old PDF is archived). An unknown Proof
ID is flagged and ignored. The approval date and reference are pre-filled in
the approval prompts, and the operator still confirms them.
