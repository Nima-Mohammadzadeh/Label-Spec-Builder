"""Run the Proof Library app on this PC for development, with no live data.

    python tools/dev_server.py            then open http://127.0.0.1:8765/
    python tools/dev_server.py --port 9000 --password "my dev password"

It copies the bundled sample registry (808 proofs) into a temporary folder, uses an empty
temporary proof folder, and turns on Proof Management with the temporary admin sign-in
(user Admin, password ADMIN1234; --password uses your own instead) so every tab of the HTML app works.
--demo also links jobs 10001-10003 in _Job_Links/Job_Links.csv so job-number search can be tried. Edit files in app/web and
refresh the browser: no restart is needed for HTML, CSS or JavaScript changes. Restart it
after changing Python files. Nothing here touches Z:\\Proofs or the live registry.
"""
from __future__ import annotations
import argparse, shutil, sys, tempfile, threading
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / 'app'
sys.path.insert(0, str(APP))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--password', default='', help='use this management password instead of the temporary Admin / ADMIN1234 sign-in (12+ characters)')
    p.add_argument('--read-only', action='store_true', help='start without Proof Management, like a read-only QA host')
    p.add_argument('--demo', action='store_true', help='add one new PDF and one proof on hold so those tabs have something to show')
    a = p.parse_args()
    from bundled_runtime import bootstrap
    bootstrap()
    from web_host import Server, RegistryCache
    from hosted_management import Management, password_record
    tmp = Path(tempfile.mkdtemp(prefix='proof_library_dev_'))
    root = tmp / 'Proofs'; root.mkdir()
    book = tmp / 'Proof_Registry.xlsx'; shutil.copy2(APP / 'Proof_Registry_Optimized.xlsx', book)
    if a.demo:
        import label_specs, proof_handoff
        pdf, _ = label_specs.fill_template({'Customer': 'Demo Customer', 'Part Description': 'Demo label', 'UPC or Item Number': '012345678905',
                                            'Label Size': '4 x 6 in', 'Item Type': 'UPC'})
        (root / 'Demo Customer').mkdir(); (root / 'Demo Customer' / 'Demo_new_proof.pdf').write_bytes(pdf)
        proof_handoff.submit(book, root, {'Customer': 'Acme Foods', 'Part Description': '16 oz jar', 'UPC or Item Number': 'ABC123X',
                                          'Label Size': '4 x 6 in', 'Item Type': 'Non-UPC', 'Inlay': 'M4E', 'Encoding Scheme': 'SGTIN-96'})
        # Three linked jobs so job-number search has something to find.
        (root / '_Job_Links').mkdir()
        (root / '_Job_Links' / 'Job_Links.csv').write_text('Job Number,Proof ID,UPC / Item,Customer,Label Size\n'
            '10001,PF-87CC81B2C2E6CBFE,,,\n10002,,087818100634,,\n10003,,,AB&R,4 x 2\n', encoding='utf-8')
    cache = RegistryCache(book, root); cache.snapshot()
    m = None if a.read_only else Management(cache, password_record(a.password) if a.password else None, interval=30, temporary=not a.password)
    server = Server(('127.0.0.1', a.port), cache, [], m)
    server.label_specs = True; server.proof_handoff = True; server.home = 'workspace'
    if m: m.start()
    print(f'Proof Library dev server: http://127.0.0.1:{a.port}/')
    print(f'Sample data in {tmp}' + ('' if a.read_only else '  |  admin sign-in: Admin / ' + (a.password or 'ADMIN1234')))
    print('Press Ctrl+C to stop.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if m: m.close()
        server.server_close(); shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
