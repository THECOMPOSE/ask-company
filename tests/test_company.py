import json,tempfile,threading,unittest,urllib.request,urllib.error
from pathlib import Path
from unittest.mock import patch
from ixad import accounts,config,storage,workspace,engine
from ixad.server import make_server
class CompanyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patches=[patch.object(config,"DATA",Path(self.tmp.name)),patch.object(config,"DB",Path(self.tmp.name)/"chat.sqlite3"),patch.object(accounts,"FAMILY",True)]
        for p in self.patches:p.start()
        self.s=make_server("127.0.0.1",0)
        threading.Thread(target=self.s.serve_forever,daemon=True).start()
        self.url=f"http://127.0.0.1:{self.s.server_port}"
        accounts.create("owner","owner-password-123","owner")
        accounts.create("member","member-password-123")
        self.owner=self.req("login","POST",{"username":"owner","password":"owner-password-123"})[1]["token"]
        self.member=self.req("login","POST",{"username":"member","password":"member-password-123"})[1]["token"]
    def tearDown(self):
        self.s.shutdown();self.s.server_close();workspace.TICKETS.clear();accounts.attempts.clear()
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()
    def req(self,path,method="GET",data=None,token=None):
        headers={}
        if token:headers["Authorization"]="Bearer "+token
        if data is not None:headers["Content-Type"]="application/json"
        q=urllib.request.Request(self.url+"/api/"+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
        try:
            with urllib.request.urlopen(q,timeout=10) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def w(self,action,data,token=None):return self.req("workspace/"+action,"POST",{"project":"studio",**data},token or self.owner)
    def test_private_accounts_and_owner(self):
        self.assertEqual(self.req("projects")[0],401)
        self.assertEqual(self.req("admin/users",token=self.member)[0],403)
        self.assertEqual(self.req("admin/users",token=self.owner)[0],200)
        self.assertEqual(self.req("admin/create","POST",{"username":"sister","password":"good-password-123"},self.owner)[0],200)
        self.assertEqual(self.req("memories","POST",{"content":"private"},self.owner)[0],201)
        self.assertEqual(self.req("memories",token=self.member)[1],[])
        self.assertEqual(self.w("create",{"template":"web"})[0],200)
        self.assertEqual(self.req("projects",token=self.member)[1],[])
        self.assertEqual(self.req("admin/revoke","POST",{"username":"member"},self.owner)[0],200)
        self.assertEqual(self.req("projects",token=self.member)[0],401)
    def test_drafts_preview_and_terminal_denial(self):
        self.w("create",{"template":"web"})
        self.assertEqual(self.w("write",{"path":"../bad.py","content":"bad"})[0],400)
        self.assertEqual(self.w("write",{"path":"index.html","content":"overwrite denied"})[0],400)
        with patch.object(engine,"complete",return_value=json.dumps({"summary":"Test draft","files":[{"path":"new.html","content":"<h1>Hello</h1>"}]})):
            status,out=self.w("draft",{"prompt":"Make new page","provider":"local"})
        self.assertEqual(status,200)
        self.assertEqual(self.w("read",{"path":"new.html"})[0],400)
        self.assertEqual(self.w("apply",{"id":out["id"]},self.member)[0],400)
        self.assertEqual(self.w("apply",{"id":out["id"]})[0],200)
        self.assertEqual(self.w("read",{"path":"new.html"})[1]["content"],"<h1>Hello</h1>")
        status,preview=self.w("preview",{"path":"new.html"})
        self.assertEqual(status,200)
        with urllib.request.urlopen(self.url+preview["url"]) as r:
            self.assertEqual(r.read(),b"<h1>Hello</h1>")
            self.assertIn("sandbox allow-scripts",r.headers["Content-Security-Policy"])
        self.assertEqual(self.w("prepare",{"argv":["python","main.py"]})[0],403)
    def test_vision_consent(self):
        import base64
        data="data:image/png;base64,"+base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()
        body={"image":data,"prompt":"Explain","provider":"cloud","cloud_consent":False}
        self.assertEqual(self.req("vision","POST",body,self.owner)[0],400)
        with patch.object(config,"env",side_effect=lambda key,default="":"vision-model" if key=="CLOUD_VISION_MODEL" else default),patch.object(engine,"complete",return_value="Explanation") as f:
            body["cloud_consent"]=True
            self.assertEqual(self.req("vision","POST",body,self.owner)[1]["answer"],"Explanation")
            self.assertEqual(f.call_args.kwargs["model_override"],"vision-model")
    def test_local_terminal_single_use(self):
        with patch.object(accounts,"FAMILY",False):
            workspace.create("personal","python")
            ticket=workspace.terminal_prepare("personal",["python","main.py"])
            out=workspace.terminal_run(ticket["id"])
            self.assertEqual(out["exit_code"],0)
            self.assertIn("Hello from ASK",out["output"])
            with self.assertRaises(ValueError):workspace.terminal_run(ticket["id"])
if __name__=="__main__":unittest.main()
