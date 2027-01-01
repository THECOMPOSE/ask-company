import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from ixad import config, storage, engine
from ixad.server import make_server

class MockModel(BaseHTTPRequestHandler):
    requests=[]
    fail=False
    def log_message(self,*args): pass
    def do_GET(self):
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
        self.wfile.write(json.dumps({'data':[{'id':config.LOCAL_MODEL}]}).encode())
    def do_POST(self):
        MockModel.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        body=json.dumps({"choices":[{"message":{"content":"Test model response"}}]}).encode()
        self.send_response(503 if self.fail else 200)
        self.send_header("Content-Type","application/json")
        self.end_headers()
        self.wfile.write(body)

class BackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        config.DB=Path(cls.temp.name)/"test.db"
        config.TOKEN="test-secret"
        cls.mock=ThreadingHTTPServer(("127.0.0.1",0),MockModel)
        threading.Thread(target=cls.mock.serve_forever,daemon=True).start()
        config.LOCAL_URL=f"http://127.0.0.1:{cls.mock.server_port}/v1"
        cls.server=make_server("127.0.0.1",0)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close()
        cls.mock.shutdown();cls.mock.server_close()
        cls.temp.cleanup()

    def req(self,path,method="GET",data=None,key="test-secret",origin=None):
        headers={}
        if key: headers["Authorization"]="Bearer "+key
        if data is not None: headers["Content-Type"]="application/json"
        if origin: headers["Origin"]=origin
        req=urllib.request.Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
        try:
            with urllib.request.urlopen(req,timeout=8) as r:
                return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            return e.code,json.load(e)

    def test_full_chat_memory_export(self):
        status,mem=self.req("/api/memories","POST",{"content":"I use FL Studio."})
        self.assertEqual(status,201)
        cid=self.req("/api/conversations","POST",{"mode":"STUDIO"})[1]["id"]
        status,result=self.req("/api/chat","POST",{"conversation_id":cid,"mode":"STUDIO","provider":"auto","message":"Help me plan a track"})
        self.assertEqual(status,200)
        self.assertEqual(result["provider"],"local")
        self.assertIn("I use FL Studio.",MockModel.requests[-1]["messages"][0]["content"])
        self.assertEqual(len(self.req("/api/conversations/"+cid)[1]["messages"]),2)
        self.assertEqual(self.req("/api/export")[0],200)
        self.assertEqual(self.req("/api/memories/"+mem["id"],"DELETE")[0],200)
        self.assertEqual(self.req("/api/conversations/"+cid,"DELETE")[0],200)
        self.assertEqual(self.req("/api/conversations/"+cid)[0],404)

    def test_auth_and_cross_origin(self):
        self.assertEqual(self.req("/api/status",key="")[0],401)
        self.assertEqual(self.req("/api/status",key="wrong")[0],401)
        self.assertEqual(self.req("/api/memories","POST",{"content":"x"},origin="https://example.org")[0],403)
        self.assertEqual(self.req("/api/status")[0],200)

    def test_health(self):
        code,result=self.req("/api/health")
        self.assertEqual(code,200)
        self.assertTrue(result["ready"])
        self.assertEqual(result["model"],config.LOCAL_MODEL)

    def test_validation(self):
        self.assertEqual(self.req("/api/conversations","POST",{"mode":"BAD"})[0],400)
        self.assertEqual(self.req("/api/memories","POST",{"content":""})[0],400)
        self.assertEqual(self.req("/api/chat","POST",{"mode":"NEXUS","provider":"auto","message":"Hi","conversation_id":"missing"})[0],400)

    def test_fallback_privacy(self):
        c={"messages":[]}
        with patch.object(config,"ALLOW_CLOUD_AUTO",False),patch.object(config,"CLOUD_KEY","fake"),patch.object(engine,"complete",side_effect=engine.EngineError("Local down")) as f:
            with self.assertRaises(engine.EngineError): engine.respond("NEXUS","auto",c,"hello")
            self.assertEqual(f.call_count,1)
        with patch.object(config,"ALLOW_CLOUD_AUTO",True),patch.object(config,"CLOUD_KEY","fake"),patch.object(engine,"complete",side_effect=[engine.EngineError("Local down"),"cloud response"]) as f:
            self.assertEqual(engine.respond("NEXUS","auto",c,"hello"),("cloud response","cloud"))
            self.assertEqual([call.args[0] for call in f.call_args_list],["local","cloud"])

    def test_failure_does_not_save_fake_response(self):
        cid=self.req("/api/conversations","POST",{"mode":"NEXUS"})[1]["id"]
        with patch.object(engine,"complete",side_effect=engine.EngineError("Unavailable")):
            self.assertEqual(self.req("/api/chat","POST",{"conversation_id":cid,"mode":"NEXUS","provider":"local","message":"hey"})[0],503)
        self.assertEqual(self.req("/api/conversations/"+cid)[1]["messages"],[])

    def test_discord_title(self):
        cid=self.req("/api/conversations","POST",{"mode":"NEXUS","title":"Discord 123"})[1]["id"]
        self.assertEqual(self.req("/api/conversations/"+cid)[1]["title"],"Discord 123")

    def test_static_assets(self):
        for path in ("/","/app.js","/app.css","/manifest.webmanifest","/icon.png","/icon-512.png","/sw.js"):
            with urllib.request.urlopen(self.base+path) as r:
                self.assertEqual(r.status,200)
                self.assertTrue(r.read())

    def test_lan_requires_key(self):
        with patch.object(config,"TOKEN",""):
            with self.assertRaises(RuntimeError): make_server("0.0.0.0",0)

if __name__=="__main__":
    unittest.main()
