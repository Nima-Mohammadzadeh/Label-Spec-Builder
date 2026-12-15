import ipaddress,json,socket,subprocess,sys,tempfile,threading,unittest
from pathlib import Path
from lan_setup import validate_lan, update_config, browser_url, firewall_command, private_address
from web_host import Server,RegistryCache,settings,check_listener
from proof_lookup import DEMO_BOOK,sha256

class LANTests(unittest.TestCase):
    def test_private_configuration_only(self):
        for addr,port,net in [('0.0.0.0',8765,'10.0.0.0/24'),('127.0.0.1',8765,'10.0.0.0/24'),('8.8.8.8',8765,'10.0.0.0/24'),('10.0.0.4',0,'10.0.0.0/24'),('10.0.0.4',8765,'0.0.0.0/0'),('10.0.0.4',8765,'')]:
            with self.assertRaises(ValueError):validate_lan(addr,port,net)
        self.assertEqual(validate_lan('10.44.4.5',8765,'10.44.4.66/24'),('10.44.4.5',8765,['10.44.4.0/24']))
        self.assertEqual(validate_lan('10.44.4.5',8765,'10.44.5.0/24')[2],['10.44.5.0/24','10.44.4.5/32'])
    def test_approval_and_preserve_source(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'host.json';base={'bind':'127.0.0.1','port':8765,'lan_approved':False,'allowed_clients':[],'proof_root':'Z:\\Proofs','workbook':'Z:\\custom.xlsx','tls_certificate':'','tls_private_key':''};p.write_text(json.dumps(base));original=p.read_bytes()
            with self.assertRaises(PermissionError):update_config(p,'10.44.4.5',8765,'10.44.4.0/24',check_bind=False)
            self.assertEqual(original,p.read_bytes())
            c=update_config(p,'10.44.4.5',9876,'10.44.4.0/24',approved=True,check_bind=False)
            self.assertEqual(c['workbook'],base['workbook']);self.assertEqual(c['proof_root'],base['proof_root']);self.assertEqual(str(settings(p)[0]),'10.44.4.5');self.assertEqual(browser_url(c),'http://10.44.4.5:9876/')
            command=firewall_command(c);self.assertIn("-LocalAddress '10.44.4.5' -LocalPort 9876",command);self.assertIn("-RemoteAddress '10.44.4.0/24' -Profile Domain,Private",command);self.assertNotIn('Any',command)
    def test_local_readiness(self):
        server=Server(('127.0.0.1',0),RegistryCache(DEMO_BOOK,DEMO_BOOK.parent),[]);th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
        try:check_listener('127.0.0.1',server.server_port)
        finally:server.shutdown();server.server_close();th.join(3)
    def test_allowlist(self):
        server=Server(('127.0.0.1',0),RegistryCache(DEMO_BOOK,DEMO_BOOK.parent),[ipaddress.IPv4Network('10.44.4.0/24')])
        try:
            self.assertTrue(server.verify_request(None,('10.44.4.12',1234)));self.assertFalse(server.verify_request(None,('10.44.5.12',1234)));self.assertFalse(server.verify_request(None,('8.8.8.8',1234)))
        finally:server.server_close()
    def test_private_interface_http(self):
        from lan_setup import local_adapters
        candidates=[r[0] for r in local_adapters()]
        try:candidates.extend(socket.gethostbyname_ex(socket.gethostname())[2])
        except OSError:pass
        candidates=[ip for ip in candidates if private_address(ipaddress.IPv4Address(ip))]
        if not candidates:self.skipTest('No private IPv4 interface available; run a second-PC test onsite')
        ip=candidates[0];net=ipaddress.IPv4Network(ip+'/32');before=sha256(DEMO_BOOK)
        server=Server((ip,0),RegistryCache(DEMO_BOOK,DEMO_BOOK.parent),[net]);th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
        try:
            check_listener(ip,server.server_port)
            # A separate process must connect to the private address, with no proxy.
            client="import http.client,sys; c=http.client.HTTPConnection(sys.argv[1],int(sys.argv[2]),timeout=15); c.request('GET','/'); r=c.getresponse(); assert r.status==200; assert b'808 reviewed proofs' in r.read(); c.close()"
            subprocess.run([sys.executable,'-c',client,ip,str(server.server_port)],check=True,timeout=22)
            self.assertEqual(sha256(DEMO_BOOK),before)
        finally:server.shutdown();server.server_close();th.join(3)
if __name__=='__main__':unittest.main()
