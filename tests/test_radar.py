import json, unittest, threading, urllib.request, urllib.error, io
from unittest.mock import patch
import app, core, evaluate

class TestRadar(unittest.TestCase):
    def test_collision(self):
        a=core.analyze("Final 30 Aralık 2026 09.00.\nTeslim 30/12/2026 09:00.","rules")
        self.assertEqual(len(a['events']),2)
        self.assertTrue(all(e["collision"] for e in a["events"]))

    def test_missing(self):
        self.assertEqual(core.parse_time("31 Şubat 2027 saat 09.00")[:2],(None,'09:00'))
        self.assertEqual(core.parse_time("Son teslim yarın")[:2],(None,None))

    def test_dates(self):
        self.assertEqual(core.parse_time("Son tarih 23.10.2026.")[1],None)
        self.assertEqual(core.parse_time("4 MAYIS 2027, 8.05")[:2],('2027-05-04','08:05'))
        self.assertIsNone(core.parse_time("05/08/2027 veya 06/08/2027")[0])

    def test_invalid_reference(self):
        for item in (2, True, "1", -1, 0):
            with self.assertRaises(ValueError):
                core.validate({"events":[dict(kind="teslim",line=item)]},['Veri'])

    def test_no_model_date(self):
        with self.assertRaises(ValueError):
            core.validate({"events":[dict(kind="teslim",line=1,date="uydurma")]},["Veri"])

    def test_deduplicate(self):
        self.assertEqual(len(core.validate({"events":[dict(kind="sınav",line=1)]*2},['Final'])),1)

    def test_size(self):
        for s in (' ',None,'x'*5001,'x\n'*61):
            with self.assertRaises(ValueError):
                core.lines_of(s)

    def test_mock_ollama(self):
        for v in ['v1','v2']:
            body={"message":{"content":json.dumps({"events":[dict(kind="teslim",line=1)]})}}
            with patch('core.urllib.request.urlopen',return_value=io.BytesIO(json.dumps(body).encode())) as mock:
                ans=core.analyze("Raporu 22.12.2026 saat 08:30'da gönder.",v)
                sent=json.loads(mock.call_args.args[0].data)
                self.assertEqual([m['role'] for m in sent['messages']],['system','user'])
                self.assertEqual(ans['events'][0]['time'],'08:30')
                self.assertEqual(sent['format'],'json')

    def test_score(self):
        self.assertFalse(evaluate.score([["sınav",1,None,None]],[])["exact"])
        self.assertTrue(evaluate.score([],[])["exact"])

    def test_http(self):
        with app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            base="http://127.0.0.1:"+str(server.server_port)
            try:
                for path in ('/','/style.css','/ui.js','/examples'):
                    with urllib.request.urlopen(base+path) as res:
                        self.assertEqual(res.status,200)
                request=urllib.request.Request(base+'/analyze',json.dumps(dict(text='Final 18.12.2026',version='rules')).encode(),{'Content-Type':'application/json'})
                with urllib.request.urlopen(request) as res:
                    self.assertEqual(json.load(res)['events'][0]['date'],'2026-12-18')
            finally:
                server.shutdown()
                thread.join()

if __name__=='__main__':
    unittest.main()
