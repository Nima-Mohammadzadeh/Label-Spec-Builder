# One-page workspace (V2.25)

Open the host in a browser: `http://<host>:<port>/` (the launcher has a button for it).
Everything happens on that one page. Pick a tab across the top.

| Tab | Who | What it does |
| --- | --- | --- |
| Find a proof | Everyone | Scan a UPC or search. Click a row to see its details beside the list: approval date, next review, Open verified PDF, Build a new proof from this one. Read-only. |
| Build a proof | Everyone | The Label Spec Builder. "Send to Proof Library" puts the proof on hold. |
| Proofs on hold | Admin | Approve and publish (approval date + confirm tick) or take off hold. |
| New PDFs | Admin | New PDFs found in the proof folders. Sign in and sign out here. |
| Follow-ups | Admin | Customer control center: renewals, missing items, approvals. |
| Reports | Admin | CSV downloads (artwork age, coverage, customer actions, follow-up history). |

The admin tabs only appear when the host runs with management turned on, and they
ask for the management password. The tab counts (on hold, new PDFs, overdue
follow-ups) show after sign-in and refresh every 15 seconds.

## Settings (Host_Configuration.json)

- `"home_page": "classic"` keeps the old QA search page at `/`. The old page is
  always at `/search`, and `/?q=...` bookmarks still work.
- `"label_specs_shared"` and `"proof_handoff"` work as before.

## How it is built

`app/workspace.py` serves the page, its script and style, and two read-only JSON
endpoints: `/api/search` (same rules as the QA search) and `/api/proof/<id>`.
Admin tabs show the existing management pages inside the page (same handlers,
same sign-in, same CSRF and origin checks). `/embed.js` hides a page's own header
when it is shown inside the workspace. `/manage/api/summary` gives the tab counts
to a signed-in administrator only.
