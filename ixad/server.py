import argparse, hmac, ipaddress, json, mimetypes, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import config, storage, engine, accounts, workspace

WEB = config.ROOT / "web"
chat_lock = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    server_version = "IXAD/3.0"

    def log_message(self, fmt, *args):
        print("[IXAD]", fmt % args, flush=True)

    def send_bytes(self,status,content,ctype):
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)

    def json(self,status,value):
        self.send_bytes(status,json.dumps(value,ensure_ascii=False).encode(),"application/json; charset=utf-8")

    def bearer(self):
        value=self.headers.get("Authorization","")
        return value[7:] if value.startswith("Bearer ") else ""

    def authorized(self):
        accounts.USER.set(None)
        if accounts.FAMILY:
            name=accounts.authenticate(self.bearer())
            if name:
                accounts.USER.set(name)
                storage.init()
                return True
            return False
        if config.TOKEN:
            return hmac.compare_digest(self.headers.get("Authorization","").encode(),("Bearer "+config.TOKEN).encode())
        try:
            host = urllib.parse.urlsplit("//"+self.headers.get("Host","")).hostname
            return host in ("127.0.0.1","localhost","::1") and ipaddress.ip_address(self.client_address[0]).is_loopback
        except ValueError:
            return False

    def check_origin(self):
        origin = self.headers.get("Origin")
        if origin:
            parsed = urllib.parse.urlsplit(origin)
            if parsed.scheme not in ("http","https") or parsed.netloc != self.headers.get("Host"):
                self.json(403,{"error":"Cross-origin requests are blocked."})
                return False
        return True

    def check_api(self):
        if not self.check_origin():return False
        if not self.authorized():
            self.json(401,{"error":"Sign in to your ASK account." if accounts.FAMILY else "Enter the IXAD access key."})
            return False
        return True

    def read_body(self,max_length=200_000):
        if self.headers.get("Content-Type","").split(";")[0].strip() != "application/json":
            raise ValueError("Expected JSON.")
        length = int(self.headers.get("Content-Length","0"))
        if not 0 < length <= max_length:
            raise ValueError("Invalid request size.")
        value = json.loads(self.rfile.read(length))
        if not isinstance(value,dict):
            raise ValueError("Expected a JSON object.")
        return value

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if path == "/api/session":
            if not self.check_origin():return
            name=accounts.authenticate(self.bearer()) if accounts.FAMILY else None
            self.json(200,{"family":accounts.FAMILY,"user":name,"terminal_enabled":not accounts.FAMILY,"role":accounts.role(name) if name else None})
            return
        if path.startswith("/preview/"):
            try:
                _,_,key,rel=path.split("/",3)
                filename,data=workspace.preview_file(key,urllib.parse.unquote(rel))
                self.send_response(200)
                self.send_header("Content-Type",mimetypes.guess_type(filename)[0] or "application/octet-stream")
                self.send_header("Content-Length",str(len(data)))
                self.send_header("Cache-Control","no-store")
                self.send_header("X-Content-Type-Options","nosniff")
                self.send_header("Referrer-Policy","no-referrer")
                self.send_header("Content-Security-Policy","sandbox allow-scripts; default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'none'; form-action 'none'; frame-ancestors 'self'; base-uri 'none'")
                self.end_headers();self.wfile.write(data)
            except (ValueError,OSError):self.json(404,{"error":"Preview unavailable."})
            return
        if path.startswith("/api/"):
            if not self.check_api(): return
            if path == "/api/status":
                self.json(200,{"local_model":config.LOCAL_MODEL,"cloud_model":config.CLOUD_MODEL,"cloud_configured":bool(config.CLOUD_KEY),"auto_cloud":config.ALLOW_CLOUD_AUTO,"modes":config.MODES,"default_provider":config.env("ASK_DEFAULT_PROVIDER","cloud" if accounts.FAMILY else "auto")})
            elif path == "/api/health": self.json(200,engine.health())
            elif path == "/api/projects": self.json(200,workspace.list_projects())
            elif path == "/api/admin/users":
                if accounts.FAMILY and accounts.role(accounts.USER.get())=="owner":self.json(200,accounts.user_records())
                else:self.json(403,{"error":"Owner only."})
            elif path == "/api/conversations": self.json(200,storage.conversations())
            elif path.startswith("/api/conversations/"):
                c=storage.get_conversation(path.split("/")[-1])
                self.json(200,c) if c else self.json(404,{"error":"Conversation not found."})
            elif path == "/api/memories": self.json(200,storage.memories())
            elif path == "/api/export": self.json(200,storage.export())
            else: self.json(404,{"error":"Not found."})
            return
        files = {"/":"index.html","/index.html":"index.html","/app.css":"app.css","/app.js":"app.js","/manifest.webmanifest":"manifest.webmanifest","/sw.js":"sw.js","/icon.png":"icon.png","/icon-512.png":"icon-512.png","/workspace.js":"workspace.js"}
        name = files.get(path)
        if not name:
            self.json(404,{"error":"Not found."}); return
        p=WEB/name
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if name.endswith(".js"): ctype="application/javascript"
        self.send_bytes(200,p.read_bytes(),ctype)

    def do_POST(self):
        path=urllib.parse.urlsplit(self.path).path
        if path=="/api/login":
            if not self.check_origin():return
            if not accounts.FAMILY:self.json(404,{"error":"Family mode is disabled."});return
            try:
                body=self.read_body()
                token=accounts.login(body.get("username",""),body.get("password",""),self.client_address[0])
                self.json(200,{"token":token,"user":body["username"]})
            except (ValueError,TypeError) as e:self.json(401,{"error":str(e)})
            return
        if not self.check_api(): return
        try:
            body=self.read_body(7_100_000 if path=="/api/vision" else 200_000)
            if path=="/api/vision":
                self.json(200,engine.vision(body.get("prompt"),body.get("image"),body.get("provider","auto"),body.get("cloud_consent",False)));return
            if path.startswith("/api/admin/"):
                if not accounts.FAMILY or accounts.role(accounts.USER.get())!="owner":self.json(403,{"error":"Owner only."});return
                name=body.get("username","")
                if path=="/api/admin/create":accounts.create(name,body.get("password",""),"member")
                elif path=="/api/admin/reset":
                    if accounts.role(name)!="member":raise ValueError("Owner passwords can only be reset using the server CLI.")
                    accounts.reset_password(name,body.get("password",""))
                elif path=="/api/admin/revoke":
                    if accounts.role(name)!="member":raise ValueError("Only member sessions can be revoked here.")
                    accounts.revoke(name)
                else:self.json(404,{"error":"Not found."});return
                self.json(200,{"ok":True});return
            if path=="/api/logout":
                if accounts.FAMILY:accounts.logout(self.bearer())
                self.json(200,{"ok":True});return
            if path.startswith("/api/workspace/"):
                action=path.rsplit("/",1)[-1];name=body.get("project","")
                if action=="create":out={"project":workspace.create(name,body.get("template","empty"))}
                elif action=="tree":out=workspace.tree(name)
                elif action=="read":out=workspace.read(name,body.get("path"))
                elif action=="mkdir":workspace.mkdir(name,body.get("path"));out={"ok":True}
                elif action=="write":out=workspace.write(name,body.get("path"),body.get("content"),body.get("revision"))
                elif action=="draft":out=workspace.draft(name,body.get("prompt"),body.get("provider","auto"))
                elif action=="drafts":out=workspace.drafts(name)
                elif action=="apply":out=workspace.apply(body.get("id"),body.get("overwrite",False))
                elif action=="preview":out={"url":workspace.preview(name,body.get("path"))}
                elif action in ("prepare","execute"):
                    if accounts.FAMILY or not ipaddress.ip_address(self.client_address[0]).is_loopback or urllib.parse.urlsplit("//"+self.headers.get("Host","")).hostname not in ("127.0.0.1","localhost","::1"):
                        self.json(403,{"error":"Terminal execution is available only on the personal local instance."});return
                    out=workspace.terminal_prepare(name,body.get("argv")) if action=="prepare" else workspace.terminal_run(body.get("id"))
                else:self.json(404,{"error":"Unknown workspace action."});return
                self.json(200,out);return
            if path == "/api/conversations":
                mode=body.get("mode","NEXUS")
                if mode not in config.MODES: raise ValueError("Invalid mode.")
                title=body.get("title","New conversation")
                if not isinstance(title,str) or not 1<=len(title.strip())<=80: raise ValueError("Invalid title.")
                self.json(201,{"id":storage.create_conversation(mode,title.strip())})
            elif path == "/api/memories":
                content=body.get("content","")
                if not isinstance(content,str) or not 0<len(content.strip())<=600: raise ValueError("Memory must contain 1–600 characters.")
                self.json(201,{"id":storage.remember(content.strip())})
            elif path == "/api/chat":
                mode,provider,prompt,cid=body.get("mode","NEXUS"),body.get("provider","auto"),body.get("message",""),body.get("conversation_id")
                if mode not in config.MODES or provider not in ("auto","local","cloud"): raise ValueError("Invalid mode or provider.")
                if not isinstance(prompt,str) or not 0<len(prompt.strip())<=12000: raise ValueError("Message must contain 1–12,000 characters.")
                if not isinstance(cid,str): raise ValueError("Select a conversation.")
                with chat_lock:
                    c=storage.get_conversation(cid)
                    if not c: raise ValueError("Conversation not found.")
                    answer,used=engine.respond(mode,provider,c,prompt.strip())
                    storage.add_pair(cid,mode,prompt.strip(),answer,used)
                self.json(200,{"answer":answer,"provider":used,"conversation_id":cid})
            else: self.json(404,{"error":"Not found."})
        except (ValueError,TypeError,OSError) as e: self.json(400,{"error":str(e)})
        except engine.EngineError as e: self.json(503,{"error":str(e)})

    def do_DELETE(self):
        if not self.check_api(): return
        path=urllib.parse.urlsplit(self.path).path
        if path.startswith("/api/memories/"): ok=storage.forget(path.split("/")[-1])
        elif path.startswith("/api/conversations/"):
            with chat_lock: ok=storage.delete_conversation(path.split("/")[-1])
        else: self.json(404,{"error":"Not found."}); return
        self.json(200 if ok else 404,{"ok":ok})

def make_server(host=None,port=None):
    host=host or config.HOST
    if host not in ("127.0.0.1","localhost","::1") and not config.TOKEN and not accounts.FAMILY:
        raise RuntimeError("Set IXAD_ACCESS_KEY before enabling LAN access.")
    if not accounts.FAMILY:storage.init()
    return ThreadingHTTPServer((host,config.PORT if port is None else port),Handler)

def main():
    p=argparse.ArgumentParser(description="IXAD AI backend")
    p.add_argument("--host",default=config.HOST)
    p.add_argument("--port",type=int,default=config.PORT)
    args=p.parse_args()
    with make_server(args.host,args.port) as server:
        print(f"IXAD AI running: http://{args.host}:{server.server_port}",flush=True)
        server.serve_forever()

if __name__=="__main__":
    main()
