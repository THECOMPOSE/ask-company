"""Launch the shared dashboard in a native window, or your browser."""
import threading, urllib.request, urllib.error, urllib.parse, webbrowser, time, sys, traceback
from ixad import config
from ixad.server import make_server

def server_exists(url):
    req=urllib.request.Request(url+"/api/status")
    if config.TOKEN: req.add_header("Authorization","Bearer "+config.TOKEN)
    try:
        with urllib.request.urlopen(req,timeout=2) as r:
            return r.status==200 and r.headers.get("Server","").startswith("IXAD/")
    except urllib.error.HTTPError as e:
        return e.code==401 and e.headers.get("Server","").startswith("IXAD/")
    except OSError:
        return False

def main():
    host="127.0.0.1" if config.HOST in ("0.0.0.0","localhost","127.0.0.1") else config.HOST
    url=f"http://{host}:{config.PORT}"
    remote=config.env("ASK_REMOTE_URL").strip()
    server=None
    if remote:
        parsed=urllib.parse.urlsplit(remote)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:raise ValueError("ASK_REMOTE_URL must be your trusted HTTPS URL.")
        url=remote
    elif not server_exists(url):
        server=make_server()
        threading.Thread(target=server.serve_forever,daemon=True).start()
    print("ASK desktop:",url,flush=True)
    try:
        try:
            import webview
        except ImportError:
            webview=None
        if webview:
            try:
                webview.create_window("ASK by IXAD",url,width=1180,height=800,min_size=(480,600))
                webview.start()
                return
            except Exception as exc:
                print("Native window unavailable; opening browser.",exc)
        webbrowser.open(url)
        if server:
            print("Keep this window open to run IXAD. Press Ctrl+C to stop.")
            while True: time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        if server:
            server.shutdown()
            server.server_close()

if __name__=="__main__":
    if sys.stdout is None or sys.stderr is None:
        config.DATA.mkdir(parents=True,exist_ok=True)
        log=open(config.DATA/"desktop.log","a",encoding="utf-8",buffering=1)
        sys.stdout=log
        sys.stderr=log
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
