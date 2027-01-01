**For the hosted family version, start with [HOSTED_SETUP.md](HOSTED_SETUP.md).** The instructions below also cover optional personal/local mode.

# ASK Company by IXAD
A self-hosted, single-user personal AI workspace with a purple Creator Studio dashboard. All clients use the same Python backend and SQLite database.

## Quick start on Windows
1. Extract this ZIP to a folder you own, e.g. Documents/IXAD_AI. Install Python 3.10+ if needed.
2. Double-click **SETUP_WINDOWS.bat**. The web backend needs no pip packages. Accept the optional desktop and Discord installations as desired.
3. Install Ollama from https://ollama.com/ and open a terminal. Run:
   ```powershell
   ollama pull qwen2.5:3b
   ```
   Ollama must be running locally. The default model is a small general-purpose model; change LOCAL_AI_MODEL in .env to another installed model if desired.
4. Double-click **START_SERVER.bat**, then open http://127.0.0.1:8765 in Chrome or Edge. Alternatively double-click **ASK.exe** (Windows x64 GUI launcher) or run **START_DESKTOP.bat** for a native WebView window (uses the running server, or starts it). If WebView support is unavailable, it opens your browser.
5. Choose Hybrid / Auto, Local AI or Cloud AI and send your first message.

**Cloud AI:** edit .env and set CLOUD_AI_KEY, CLOUD_AI_MODEL and CLOUD_AI_URL to your provider's OpenAI-compatible chat-completions settings. Restart the backend after editing. Model access and prices depend on your account/provider. No provider keys or paid services are bundled. You may leave cloud unconfigured and use local AI only. In Hybrid / Auto, local is tried first; set ALLOW_CLOUD_AUTO=true only if you explicitly agree to cloud fallback. Choosing Cloud AI directly sends context to your cloud provider.

## Linux/macOS / manual start
Run from the extracted project directory:
```sh
cp .env.example .env
python3 run.py
```
Install Ollama separately and pull the configured model. Optional dependencies:
```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-desktop.txt -r requirements-discord.txt
python -m desktop.main
```
The native desktop package is optional and may require OS-specific WebView dependencies. The browser application is the most portable option.

## Mobile
This is a responsive web app/PWA, not an Android APK or iOS app. Start the backend on your computer. To use it on another device, set IXAD_HOST=0.0.0.0 and IXAD_ACCESS_KEY to a long random password in .env; restart. On the same trusted Wi-Fi, open http://YOUR-PC-LAN-IP:8765 (find the address with ipconfig or your OS network settings). Enter the access key in Settings and connect. Allow the Python server through your firewall on **private networks only** if necessary. Do not put the service on public Wi-Fi, port-forward it, or expose it to the internet. Plain LAN HTTP is not encrypted; for private remote use or full PWA install/voice support, configure a trusted HTTPS reverse proxy or private VPN with HTTPS, and keep the service access key enabled. The service worker caches only the static interface on secure origins, not chat or memory. AI and shared memory require a live backend.

## Voice
Click Speak and allow microphone use; spoken text is inserted in the composer. Say "new conversation", "open memory", "open settings", or "send message" for basic commands. Read replies aloud with Read: on or Listen on an individual message. Recognition and speech playback depend on available browser/WebView voice APIs, permissions, voices and secure context. Some browser recognition services process speech online; use text if you prefer. For best compatibility use supported Chrome/Edge at localhost. Voice is push-to-talk, not always-on.

## Discord client (optional)
Create a bot in the Discord Developer Portal (https://discord.com/developers/applications) using an account eligible to use Discord. Add it to a private server using bot and applications.commands scopes; no privileged message-content intent is needed. Obtain a bot token securely and keep it private. Set DISCORD_BOT_TOKEN and your numeric DISCORD_OWNER_IDS (comma-separated) in .env; optionally set DISCORD_GUILD_ID for development-server command sync. Install requirements-discord.txt, keep the IXAD backend running, and double-click START_DISCORD.bat or run python -m discord_bot.main.
Slash commands: /ask, /remember, /memories, /forget, /newchat, /ixadstatus. Only configured owner IDs can use commands; responses are ephemeral when supported. Discord passes messages through its own service. Do not use this client for sensitive or identifying information. Discord conversations appear in your web/desktop history; memory is shared.

## What is included
- 8 agent modes with specialized instructions, configurable local/cloud inference and fallback.
- Persistent chat history; explicit shared notes (save/delete from Memory), included in model context with up to 30 recent entries.
- Web interface, responsive mobile view, installable PWA shell on supported secure origins, native desktop launcher, optional Discord client.
- Read-aloud and basic spoken UI commands, data export, access-key authentication for LAN, setup scripts and tests.
- Recent 12 messages (up to 3,000 characters per message) are included in model requests; older messages remain in history. Agent modes are prompt profiles, not autonomous background agents. Research mode does not have a browsing tool. There is no external action execution, scheduled job system, automatic knowledge harvesting, image/music generation or file analysis built in. The models may offer guidance on those tasks.

## Configuration and privacy
Default data: data/ixad.sqlite3 (not bundled). Set IXAD_DATA_DIR to relocate it. Back up the data directory with the server stopped, or export from Settings. Delete conversations or memories in the UI. The exported JSON contains your private data. Memory is explicitly saved, not extracted automatically. The backend is single-user: anyone with access can read the same history/memory, including Discord users you allow. Keep the access key and provider tokens out of shared folders, repositories, screenshots, and stream recordings. .env is excluded from source control. Never send secrets as memories. A cloud request includes recent conversation messages, prompt and memory. Ollama running locally does not require an external provider key. Network and service security must be configured by the operator; this is not a hardened multi-user hosted service.
The UI shows whether the backend is reachable; it does not verify model availability until you send a request. Failures are displayed instead of simulated replies.

## Project map
```
ixad/              Configuration, SQLite, model routing, HTTP API
web/               Dashboard, voice controls, mobile/PWA
desktop/           Native desktop launcher
discord_bot/       Restricted slash-command client
tests/            Backend integration tests (mock AI endpoints)
run.py            Server entry point
.env.example      Configuration template
*.bat             Windows setup and launch
```

Run backend tests: python -m unittest discover -s tests -v
No cloud calls or provider credentials are required by the tests.

## Upgrade from IXAD AI v1
Close any old IXAD server/desktop windows. Extract this release and copy its contents into the existing IXAD project folder, replacing program files but keeping your existing .env, data/ and .venv/ folders. This ZIP contains none of those folders/files. Then launch ASK.exe. The Ollama model is installed separately and does not need downloading again. The native EXE launches the Python app inside the project virtual environment, so run SETUP_WINDOWS.bat if the venv or desktop support was not installed. It is an unsigned x64 Windows GUI launcher (not a self-contained Python/Ollama installer). Its reproducible source is launcher/build_pe.py and launcher/ask.s, with an optional Go equivalent for rebuilding. Windows execution is not verified in the Linux build environment. If it does not start, use START_DESKTOP.bat to see errors; pythonw logs are in data/desktop.log. Do not bypass Windows security protections.

## Ollama troubleshooting
If ASK shows a local provider error, open CMD and run:
```
ollama list
ollama run qwen2.5:3b
```
If the connection is refused, open Ollama or run ollama serve in another terminal. If it is already running, leave it running. Check Settings > Check model in ASK. The status requires the local OpenAI-compatible models endpoint; it checks reachability and installed model name, not a live generation. Local generation timeout now defaults to 300 seconds (LOCAL_AI_TIMEOUT in .env) and output is limited to 700 tokens (LOCAL_MAX_TOKENS). Existing AI_TIMEOUT applies to the cloud provider. If the model is too slow or runs out of memory, a smaller installed model may help; set LOCAL_AI_MODEL in .env and restart. Never enable cloud fallback just to hide a local model error.

## Company version
Includes a private family account system, owner panel, project file editor, AI file drafts, approval workflow, static HTML preview, photo help, and restricted local terminal. The hosted setup uses a remote cloud AI provider; family devices do not need Ollama. See HOSTED_SETUP.md for the role and privacy limitations, deployment steps and cloud vision consent. The Windows launcher uses ASK_REMOTE_URL for the hosted app.
