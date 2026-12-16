# Setup and hosting

This guide is for whoever installs and looks after Proof Library: the host PC, the shared registry,
room network access, and upgrades. For day-to-day use see [DAILY_WORKFLOW.md](DAILY_WORKFLOW.md).

- [Requirements](#requirements)
- [How a typical install fits together](#how-a-typical-install-fits-together)
- [Install on a PC](#install-on-a-pc)
- [Point the app at the live registry](#point-the-app-at-the-live-registry)
- [Set up the shared browser host](#set-up-the-shared-browser-host)
- [Host_Configuration.json reference](#host_configurationjson-reference)
- [Upgrading](#upgrading)
- [Verifying an install](#verifying-an-install)
- [Troubleshooting](#troubleshooting)
- [Back to local-only mode](#back-to-local-only-mode)

## Requirements

- **Windows PC** with access to the proof share (normally mapped as `Z:\Proofs`, or a UNC path).
- **Python 3.10 or newer for Windows**, installed with Tcl/Tk (the default). `Launch_Proof_Library.bat`
  checks this and tells you if Python is missing. No `pip install` is ever needed; the libraries are
  bundled in `app\_vendor` (openpyxl 3.1.5, et_xmlfile 2.0.0, pypdf 5.9.0, typing_extensions).
- **Write access** to the proof root and registry folder for the one PC that publishes. QA-only PCs need
  read access, and browser clients need no access to the share at all.
- **Excel closed** on the registry while publishing (the app refuses to write while Excel holds it open).

## How a typical install fits together

```
                 Z:\Proofs (network share)
                 ├─ <Customer folders with proof PDFs>
                 └─ _Proof_Registry\Proof_Registry.xlsx  (+ _Customer_Control.json)
                              ▲
                              │ reads / writes (one publisher)
        ┌─────────────────────┴──────────────────────┐
        │  HOST PC  (Proof Library installed)        │
        │  Start shared browser host                 │
        │  http(s)://<host-ip>:8765/                 │
        └─────────────────────┬──────────────────────┘
                              │ room network (approved subnets only)
           ┌──────────────────┼──────────────────┐
       QA PC 1            QA PC 2           Admin laptop
       Edge/Chrome        Edge/Chrome       Edge/Chrome → /manage (HTTPS + password)
```

You can also run the desktop app on any PC with Python and share access, without a host. The rule that
matters is: **only one place publishes at a time**, either one desktop Proof Management window or one
shared host running in management mode.

## Install on a PC

1. Close any older Proof Library windows, hosts, and Excel.
2. Copy or extract the whole release into a **new local folder** (for example `C:\ProofLibrary`). Don't
   run it from the network share.
3. If this PC had an older version, copy its `Host_Configuration.json` into the new folder so you keep the
   registry location, network and access settings. Treat that file as private: it can hold the
   management password hash and TLS key paths.
4. Double-click `Launch_Proof_Library.bat`.
5. Optional: right-click > **Create desktop shortcut**.

The launcher can also be started directly:

| Command | Opens |
| --- | --- |
| `Launch_Proof_Library.bat` | The launcher window |
| `Launch_Proof_Library.bat --qa-only` | QA Proof Search directly (good for a workstation shortcut) |
| `Launch_Proof_Library.bat --host` | The shared browser host with its management window |
| `Launch_Proof_Library.bat --host-only` | The browser host only, read-only, without the new-proof monitor |

## Point the app at the live registry

The default registry is `Z:\Proofs\_Proof_Registry\Proof_Registry.xlsx` with proof root `Z:\Proofs`.

1. Launcher > right-click > **Setup & access** > **Check / change shared registry source**.
2. The app reads the configured workbook and shows what it found (proof counts, status). If it's right, click **No**.
3. To change it, click **Yes**, pick the live master `.xlsx`, then the proof root folder, and confirm.
   The choice is saved to `Host_Configuration.json` (`workbook` and `proof_root`).

If the host PC doesn't have `Z:` mapped, choose the UNC path of the share instead.

**First-time setup only:** *Restore bundled registry* installs the bundled 808-proof registry as the live
workbook. It shows a preview, makes a backup of any existing workbook, and requires you to type `REPLACE`.
Never use it as part of an upgrade; it replaces your live data.

## Set up the shared browser host

The host lets other PCs search proofs in a browser. It has two access modes:

| Mode | What browser users get | Requirements |
| --- | --- | --- |
| **Read-only QA** (default) | The one-page workspace with **Find a proof** and **Build a proof** (Label Spec Builder) | LAN settings below |
| **QA + protected Proof Management** | Above, plus an **Admin** tab; after sign-in: **Proofs on hold**, **New PDFs**, **Follow-ups**, **Reports** | Sign-in is user **Admin**, password **ADMIN1234** for now (see below). From other PCs, **HTTPS is required**: a TLS certificate and key from IT |

In both modes, room PCs can save shared label specs to `<proof root>\_Label_Specs` and send proofs to
*Proofs on hold*. Neither publishes anything or changes the registry; only a signed-in administrator can
publish. To make the host strictly read-only, set `label_specs_shared` and `proof_handoff` to `false` (see the
reference below).

**Temporary admin sign-in (V3.3).** Until Proof Library is joined up with Job Manager, administrators sign in
with user `Admin` and password `ADMIN1234`. It is a shared, easy-to-guess password, so keep the host on the
room network only. To use the password set in Setup & access instead, add `"temporary_admin_login": false`
to `Host_Configuration.json` and restart the host.

### 1. Room network access

Launcher > right-click > Setup & access > **Configure room network access**.

1. Pick the room-facing network adapter. The app suggests this PC's private IPv4 address and subnet;
   confirm them with IT, especially if the PC has VPN or several adapters.
2. Enter the approved client networks as CIDR ranges, comma-separated (for example `10.20.30.0/24`).
   Only private address ranges are accepted.
3. Keep port **8765** unless IT asks for another.
4. Tick *I have approval to share this service on the selected private networks* and save.
5. The dialog shows a **Windows Firewall command**. Give it to IT to run from an elevated PowerShell. It
   allows inbound TCP on that address and port, only from the listed networks, on Domain/Private profiles.
   The app never changes the firewall itself.

The host also checks each client's address against the allowed networks, so an unapproved PC is refused
even if the firewall lets it through.

### 2. Hosted access mode

Launcher > right-click > Setup & access > **Configure hosted access (QA / Management)**.

- Choose **Read-only** or **QA + protected Proof Management**.
- For management, set a strong password (12+ characters). It is stored only as a salted PBKDF2 hash.
- For management from other PCs, enter the full paths to the **PEM certificate** (with an IP SAN matching
  the host's address) and **private key** from IT. The app refuses remote management over plain HTTP.
- Protect the install folder, `Host_Configuration.json`, and the key file with Windows permissions.

The management password is a shared administrator gate, not individual user accounts. Sessions expire
after 30 minutes idle, logins are rate-limited, and forms are protected against cross-site requests.

### 3. Start the host

1. Launcher > **Start everything** (or right-click > Shared host > **Start shared browser host only**). Confirm the mode and address if asked.
2. The app binds to the chosen address, checks that it responds, then opens the management window with
   the real URL and a **Copy QA address** button. Example only: `http://192.168.1.25:8765/`.
3. Keep that window open (minimising is fine). **Closing it stops the host.** Stop it gracefully and let
   any publish finish first.
4. On a **second physical PC**, open the URL in Edge or Chrome. You get the one-page workspace
   ([ONE_PAGE_WORKSPACE.md](ONE_PAGE_WORKSPACE.md)). On **Find a proof**, search a known UPC and open its PDF.
   On the host itself, the launcher's right-click > Shared host > **Open the workspace** does the same.

For permanent use, IT should give the host a fixed IP or DHCP reservation, keep it powered on, and agree on
how the host is started after a reboot. Restart the host after changing any access setting.

## Host_Configuration.json reference

Lives in the install folder (next to `Launch_Proof_Library.bat`). Edit it through the launcher dialogs
where possible; they validate every value.

| Key | Default | Meaning |
| --- | --- | --- |
| `bind` | `127.0.0.1` | Address the host listens on. `127.0.0.1` means this PC only. |
| `port` | `8765` | TCP port for the browser host. |
| `lan_approved` | `false` | Set by the network dialog when you confirm approval. |
| `allowed_clients` | `[]` | Approved client networks (CIDR). |
| `proof_root` | `Z:\Proofs` | Folder holding the customer proof folders. |
| `workbook` | `""` | Live master registry. Blank means `<proof_root>\_Proof_Registry\Proof_Registry.xlsx`. |
| `host_access` | `read-only` | `read-only` or `management`. |
| `management_password` | (absent) | Salted password hash, written by the access dialog. Never type it by hand. |
| `tls_certificate`, `tls_private_key` | `""` | Absolute paths to PEM files. Both or neither. |
| `home_page` | (absent) = workspace | Set to `"classic"` to keep the pre-V2.25 QA search page at `/`. The classic page is always at `/search`. |
| `label_specs_shared` | (absent) = `true` | `false` stops the host saving specs to `_Label_Specs`; the builder then saves on each PC. |
| `proof_handoff` | (absent) = `true` | `false` turns off *Send to Proof Library* from the Spec Builder. |

The last three are optional and not in the shipped file; add them only to change the default. Restart the host after editing.

## Upgrading

Existing installs are upgraded **in place** with the release's updater package. For V2.28.0 that is the
*Proof Library V2.28.0 in-place updater* zip. It upgrades an unmodified install of **V2.17, V2.18, V2.19, V2.20,
V2.22.0, V2.22.1, V2.23.0, V2.24.0, V2.24.1, V2.25.0, V2.26.0 or V2.27.0** straight to V2.28.0.

1. Close Proof Library, the Proof Monitor, the shared host, and Excel.
2. Back up the app folder, the live workbook, and its `_Customer_Control.json` using your normal IT backup.
3. Extract the zip to a **separate folder**, not on top of the install. It contains `READ_ME_FIRST.txt`,
   `Check_Update_Compatibility.bat`, `Run_Proof_Library_Updater.bat`, `Rollback_Last_Update.bat`, and the
   updater files.
4. Run **`Check_Update_Compatibility.bat`** and pick the existing install folder. This is a dry run: it checks
   every installed file against the known hashes for its version, lists what it would change, and changes nothing.
   It refuses a hand-edited or running install.
5. Run **`Run_Proof_Library_Updater.bat`**, pick the same folder, and type `UPDATE`.
6. Start Proof Library normally and press **Start everything**. The first time, it offers to move the old
   release notes, test logs and older update backups to `_Archive` (see *Cleaning up the install folder*).
   The launcher title and header should show **V2.28.0**, and `http://<host>:8765/health` should return
   `"version":"2.28.0"`.
7. Run right-click > Checks & support > **Full release checks** and **Live registry check**, then check from the host
   and a second PC.

The updater only replaces software files. It never touches proof PDFs, the Excel registry,
`_Customer_Control.json`, or `Host_Configuration.json`, and it keeps a backup of every replaced file in
`<install>\Update_Backups\`.

**To roll back**, run `Rollback_Last_Update.bat` and type `ROLLBACK`. It restores the previous software files
only; your data is unaffected either way.

Things operators will notice after upgrading from V2.20 or older: duplicate PDF copies start moving to
`<proof root>\_Cleanup\` (turn it off or undo it from **Options** in the Proof Monitor), the browser home page
is the tabbed workspace, and publishing asks for the approval date only.

Each start is logged to `%LOCALAPPDATA%\Proof_Library\Version_History.csv`, so you can confirm which version
each PC ran and when.

### Cleaning up the install folder

Updaters add files but never remove them, so older installs collect old release notes, test logs and backups.
**Start everything** checks for these each time and asks once; **right-click > Tidy up > Clean up old files**
does the same on its own. Anything it finds is **moved, never deleted**, to
`<install>\_Archive\Cleanup_<date_time>\` with a `cleanup_log.csv`, and **Undo last cleanup** puts it back.

It moves: the release notes, verification notes and test logs that V2.16 to V2.26 shipped (now collected in
[RELEASE_HISTORY.md](RELEASE_HISTORY.md)); Python caches and leftover updater temp files; every backup in
`Update_Backups` except the newest (which `Rollback_Last_Update.bat` uses); duplicate downloads such as
`launcher (1).py`; updater folders or zips saved inside the install folder; and launcher logs older than 30 days.

It never touches the proof share, any `.xlsx`, `.json` or `.csv` file (registry, `Customer_Control.json`,
`Host_Configuration.json`), the bundled packages, `docs`, `templates`, or any file the current version ships.
Delete an `_Archive\Cleanup_...` folder yourself once you're happy. From a command prompt in the `app` folder,
`python install_cleanup.py` previews, `--apply` moves, and `--undo-last` restores.

**Without the updater** (a new PC or a full install): install into a new folder as above, copy the old
`Host_Configuration.json` across, and point at the same live registry. No release so far has needed a
data migration; the release notes for each version say if one does.

## Verifying an install

All of these are in the launcher's right-click menu under **Checks & support** (the coverage report is under **Reports**):

| Check | What it tells you |
| --- | --- |
| **Live registry check** | The configured workbook opens and its records are valid. |
| **Full PDF link check** | Every registered PDF exists and matches its stored SHA-256. Read-only; can take minutes over the network. |
| **Full release checks** | Runs the automated test suite and desktop GUI checks on this PC. |
| **Current proof coverage report** | Compares the registry against an active item CSV (optional). See [DAILY_WORKFLOW.md](DAILY_WORKFLOW.md#reports). |
| **Offline sample** | Opens the bundled sample registry read-only, to check the app works without the share. |

Before rolling out to the department, also do an onsite check with a **copy** of the workbook and some test
PDFs: publish a test proof, replace it with a second one, confirm the old one is archived, and confirm
both host modes work from a second PC.

## Troubleshooting

From a client PC, in PowerShell (use the host's real address and port):

```powershell
Test-NetConnection -ComputerName HOST_IP -Port 8765
```

| Symptom | Check |
| --- | --- |
| `TcpTestSucceeded : False` | Host window still open? Address and port match? Host IP changed? Firewall rule active on the right profile? IT allows routing between the subnets? |
| TCP works but the page won't load | Is the client's IP in `allowed_clients`? Proxy settings? `http` vs `https`? Certificate trusted on the client? |
| Sign-in to management fails in Chrome or Edge | Upgrade to V2.25.0 or later (fixes a rejected-origin problem). Check you're on the `https://` address for remote management. |
| Page loads, no proofs | Open `http://HOST_IP:8765/health`. Then check the registry source and the Reviewed count on the host. Don't restore the bundled registry. |
| PDF won't open | The host's own access to the proof share, and the recorded path and hash (run Full PDF link check). Client drive mapping is not needed. |
| "Port in use" | An old host is still running, or pick another approved port and update the firewall rule and bookmarks. |
| Publishing is refused | Close Excel on the workbook. Make sure no other management window or host is publishing. |
| Host address changed | Re-run room network setup, have IT update the firewall rule, restart the host, update bookmarks. |

`/health` returns a small JSON status: `ok`, the access mode, the registry revision, the app `version`, and when the
host `started`. It never exposes paths, customers, or settings. Use the version to confirm a client is talking to
the host you just upgraded.

## Back to local-only mode

Close the host, then either use the network dialog again or edit `Host_Configuration.json`: set `bind` to
`127.0.0.1`, `lan_approved` to `false`, and `allowed_clients` to `[]`. Ask IT to remove the firewall rule
if it's no longer needed. No proof or registry changes are required.
