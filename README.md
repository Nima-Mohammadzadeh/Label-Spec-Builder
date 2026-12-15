# Proof Library

Windows desktop and intranet app that helps the encoding team find the correct
customer proof, spot outdated or superseded artwork, and follow up on missing
customer approvals.

Current release: **V2.20 (QA Workflow and Performance)**. See
[WHAT_IS_NEW_V2_20.txt](WHAT_IS_NEW_V2_20.txt) and [START_HERE.txt](START_HERE.txt).

## Layout

The repository mirrors the release ZIP exactly:

```
Launch_Proof_Library.bat     entry point (runs app\launcher.py)
Host_Configuration.json      host settings (keep your live copy on upgrade)
*.txt                        release notes, setup guides, verification logs
app/                         application modules, tests, bundled sample registry
app/assets/                  icons and images
app/_vendor/                 bundled openpyxl 3.1.5, pypdf 5.9.0, et_xmlfile 2.0.0, typing_extensions
```

Dependencies are vendored on purpose: the app never pip-installs at runtime.

## Running the tests

Python 3.10+ with Tk is required. From the `app` folder:

```
set PYTHONPATH=_vendor          (Windows)
python -m unittest test_bundled_restore test_coverage test_customer_control test_fixture_approval test_hosted_management test_incremental test_lan_setup test_monitor test_optimization test_proof_age test_publish_naming test_registry_source test_release test_revisions test_v219_optimization test_v220_workflow test_v26 test_web_host
```

On Linux, `PYTHONPATH=_vendor xvfb-run -a python3 -m unittest ...` works the same way.
The `*_gui_test.py` and `*_smoke_test.py` files are separate desktop checks.
