# One-page workspace (V2.25, rebuilt as one HTML app in V3.0)

Open the host in a browser: `http://<host>:<port>/` (the launcher has a button for it).
Everything happens on that one page. Pick a tab across the top.

| Tab | Who | What it does |
| --- | --- | --- |
| Find a proof | Everyone | One box: scan or type a UPC, customer, job number or label size (`4x2`); results follow as you type and Esc clears. One match opens its details by itself, and the search text stays selected for the next scan. Details start with a coloured box that says what to do with that proof (approval on file, ask your lead, or do not encode yet), then approval date, next review, Open verified PDF, Build a new proof from this one. Read-only. |
| Build a proof | Everyone | The Label Spec Builder. "Send to Proof Library" puts the proof on hold. |
| Proofs on hold | Admin | Approve and publish (approval date + confirm tick) or take off hold. |
| New PDFs | Admin | New PDFs found in the proof folders. |
| Follow-ups | Admin | Customer control center: renewals, missing items, approvals. |
| Reports | Admin | CSV downloads (artwork age, coverage, customer actions, follow-up history). |

The admin tabs only appear when the host runs with management turned on. Until someone signs in
they are folded into one **Admin** tab (since V3.2), so operators only see Find a proof and
Build a proof, with just the search box. Signing in there (user `Admin`, password `ADMIN1234` for now) shows the four
admin tabs, the review shortcut chips and More filters; **Sign out** (top right) folds them back. The tab counts (on hold, new PDFs, overdue
follow-ups) show after sign-in and refresh every 15 seconds.

## Settings (Host_Configuration.json)

- `"home_page": "classic"` keeps the old QA search page at `/`. The old page is
  always at `/search`, and `/?q=...` bookmarks still work.
- `"label_specs_shared"` and `"proof_handoff"` work as before.

## How it is built

Since V3.0 the whole page is the static HTML app in `app/web` (HTML, CSS and JavaScript files you can edit
directly). Every tab is drawn by the app itself from the host's JSON API; the admin tabs no longer embed the old
server pages. The host checks every rule again (sign-in, CSRF and origin checks, approval date and confirm tick).
See [HTML_APP.md](HTML_APP.md) for the files, the API, and how to run it on your own PC.
