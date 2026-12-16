"""V2.20 UX, compliance and host caching regression tests; no customer data writes."""
from __future__ import annotations
from dataclasses import replace
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
import json,shutil,tempfile,threading,time,unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from bundled_runtime import bootstrap
bootstrap()
from proof_lookup import DEMO_BOOK,load_library,Library,sha256
from qa_workflow import signal,included
from customer_control import filtered,item_record,read_state,add_items,save_followup
from web_host import RegistryCache,Server,page

class Workflow220Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib=load_library(DEMO_BOOK)
        assert len(cls.lib.records)==808

    def test_qa_approval_triage_preserves_unknown_approval(self):
        p=next(p for p in self.lib.records if p.status=='Reviewed' and p.date)
        sig=signal(p,date(2026,11,24))
        self.assertNotEqual(sig['label'],'Approved for production')
        self.assertFalse(sig['current_documented'])
        self.assertFalse(included(sig,'documented'))
        self.assertTrue(included(sig,'attention'))
        self.assertIn(sig['bucket'],('renewal','approval','check'))

    def test_search_quick_filters_and_safe_detail(self):
        output=page(self.lib,1,{'review':['renewal'],'q':['087818100634']})
        self.assertIn('Approval not documented',output)
        self.assertIn('renewal',output)
        self.assertIn('Details',page(self.lib,1,{'q':['087818100634']}))
        self.assertNotIn('<script>alert',page(self.lib,1,{'q':['<script>alert']}))

    def test_approval_within_window_and_future_reminder(self):
        p=self.lib.records[0]
        today=date.today();modified=(today-timedelta(days=40)).isoformat()
        from customer_policy import approval_note
        p=replace(p,date=modified,notes='Previous note\n'+approval_note(today.isoformat(),'email-2026-123'))
        s=signal(p,today)
        self.assertTrue(s['current_documented'])
        self.assertTrue(included(s,'documented'))
        self.assertTrue(s['documented'])

    def test_coalesced_revision_probes_and_forced_health(self):
        with tempfile.TemporaryDirectory() as td:
            book=Path(td)/'master.xlsx';shutil.copy2(DEMO_BOOK,book)
            cache=RegistryCache(book,Path(td))
            from web_host import registry_stamp
            with patch('web_host.registry_stamp',wraps=registry_stamp) as stamp:
                cache.snapshot()
                baseline=stamp.call_count
                for _ in range(50):cache.snapshot()
                self.assertEqual(stamp.call_count,baseline)
                cache.snapshot(force=True)
                self.assertGreater(stamp.call_count,baseline)
                cache.invalidate();cache.snapshot();self.assertGreaterEqual(stamp.call_count,baseline+2)

    def test_overdue_followup_prioritization_and_resolution_gate(self):
        today=date(2026,11,24)
        def rec(key,policy,next_date='',status='To do'):
            return dict(key=key,customer='Test customer',item=key,size='4x6',pid='',policy=policy,
                due='',source='Active item list',approval='',reference='',followup=dict(status=status,next_date=next_date))
        data=[rec('old','Renewal required'),rec('urgent','Current — approval documented','2026-11-21','Awaiting approval'),rec('normal','Item proof needed')]
        self.assertEqual(filtered(data,scope='actions',today=today)[0]['key'],'urgent')
        self.assertEqual([r['key'] for r in filtered(data,scope='followup',today=today)],['urgent'])
        data[1]['followup']['status']='Resolved'
        self.assertNotIn('urgent',[r['key'] for r in filtered(data,scope='followup',today=today)])
        self.assertEqual(filtered(data,scope='actions',today=today)[0]['key'],'old')
        with tempfile.TemporaryDirectory() as td:
            book=Path(td)/'master.xlsx';shutil.copy2(DEMO_BOOK,book)
            key,item=item_record('New customer','0000333444','4x6')
            add_items(book,0,[(key,item)])
            with self.assertRaisesRegex(ValueError,'not yet confirmed current'):
                save_followup(book,1,key,'Resolved','QA','2026-11-26','No approved proof')
            self.assertEqual(read_state(book)['revision'],1)

    def test_host_status_and_fresh_details_without_login(self):
        with tempfile.TemporaryDirectory() as td:
            book=Path(td)/'master.xlsx';shutil.copy2(DEMO_BOOK,book)
            s=Server(('127.0.0.1',0),RegistryCache(book,Path(td)),[])
            t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
            url='http://127.0.0.1:'+str(s.server_port)
            try:
                with urlopen(url+'/health',timeout=12) as r:
                    data=json.loads(r.read());self.assertEqual(data['role'],'read-only-qa');self.assertEqual(data['status'],'ok')
                    self.assertNotIn('master.xlsx',str(data))
                p=self.lib.records[0]
                with urlopen(url+'/proof/'+p.id,timeout=12) as r:
                    html=r.read().decode();self.assertIn('QA proof details',html);self.assertIn('PDF last modified',html)
                    self.assertIn('Production reminder',html)
                with self.assertRaises(HTTPError) as ex:urlopen(url+'/proof/PF-0000000000000000',timeout=12)
                self.assertEqual(ex.exception.code,404);ex.exception.close()
                book.unlink()
                with self.assertRaises(HTTPError) as ex:urlopen(url+'/proof/'+p.id,timeout=12)
                self.assertEqual(ex.exception.code,503);ex.exception.close()
            finally:
                s.shutdown();s.server_close();t.join(3)

if __name__=='__main__':unittest.main(verbosity=2)
