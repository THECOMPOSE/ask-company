# Deploy ASK Company to your own HTTPS address

The hosted release is a self-hosted family web app. We did not register a domain or deploy a server. Use a domain/subdomain you control; ASK.ai is not included. A parent or trusted server administrator should operate the service.

## Requirements
- A Linux VPS or hosting environment capable of running Docker Compose and exposing HTTPS (costs vary).
- A domain or subdomain you own, with DNS pointing to the server.
- An OpenAI-compatible cloud API key and text model; select a vision-capable model for photo help. Cloud usage can be billable. This setup needs no Ollama on family devices.
- Persistent storage and regular backups. The server holds each user's private chats and code projects.

## Deploy
1. Copy the entire project to the server.
2. Copy .env.example to .env. Add these values (use actual credentials and your own domain):
   ```ini
   ASK_DOMAIN=your-own-domain.example
   CLOUD_AI_URL=https://api.openai.com/v1
   CLOUD_AI_MODEL=gpt-4.1-mini
   CLOUD_VISION_MODEL=gpt-4.1-mini
   CLOUD_AI_KEY=YOUR_PROVIDER_KEY
   ```
   Never share .env. Check model availability with your provider. DNS and firewall must allow HTTPS.
3. Run `docker compose up -d --build`.
4. Create your first owner account (interactive password input):
   ```sh
   docker compose exec ask python manage_family.py create owner --owner
   ```
5. Visit your HTTPS domain. In Settings, sign in as owner. Use Owner panel to create accounts for family members. Give credentials privately and reset them when needed.
6. Other people open the same HTTPS URL and sign in with their own accounts. No AI installation is needed on their device.

## Desktop application
Extract the full Windows ZIP on your computer. Run SETUP_WINDOWS.bat to install the optional native desktop renderer. Open .env in the extracted desktop folder and set:
```ini
ASK_REMOTE_URL=https://your-own-domain.example
```
Double-click ASK.exe. It launches the Python WebView frontend at your site URL; it does not start Ollama or a backend when ASK_REMOTE_URL is set. It is an unsigned Windows x64 launcher, not a standalone installer. START_DESKTOP.bat is an alternative with terminal diagnostics. On phone or another computer, just use the HTTPS website. On supported browsers it can be installed as a PWA.

## Optional Discord bot
Run it on a trusted host, not every family device. Create a dedicated member account for the bot and generate a 30-day token:
```sh
docker compose exec ask python manage_family.py bot-token discord-member
```
Configure DISCORD_ASK_ACCOUNT_TOKEN, IXAD_API_URL=https://your-own-domain.example, DISCORD_BOT_TOKEN, one DISCORD_OWNER_IDS user ID and ASK_DEFAULT_PROVIDER=cloud in the bot's .env. The bot can chat, save memory, list projects and request drafts for review in that account, but cannot execute commands or apply code. Keep the token private; revoke all sessions for that account in the Owner panel if compromised. Follow Discord's eligibility and age requirements.

## Security / operating limits
- Every account has separate conversations, memory and project files. Owner panel manages accounts and sessions, not private account data. Owners/the server administrator with filesystem access can access stored data; no end-to-end encryption.
- Account passwords are hashed, sessions expire, sign-outs and resets revoke sessions. Owner registration is CLI-only; there is no public self-registration.
- Deploy behind HTTPS; do not expose container port 8765 publicly. Review backups, rate limiting, updates and provider billing before inviting users. This is a prototype, not an externally audited production security system.
- Hosted/family mode blocks terminal execution for EVERY user, including owner. Remote code drafts and edits are available; previews are sandboxed and disallow network connections. Run approved code only on a trusted separate local instance or a properly isolated developer sandbox. The personal local terminal runs scripts with your own privileges, not an OS sandbox. Never execute unreviewed code. It supports Python files, Node scripts, unittest discovery and git status, with an explicit single-use approval and 25-second timeout.
- AI drafts are reviewed before applying. Each write uses a revision check; no automatic model-generated shell calls. Drafts and preview links expire after server restart or timeout. Preview links are unguessable bearer URLs, so do not share them; previews are static HTML/CSS/classic JS rather than full server apps.
- Photo help validates file format/size; cloud image processing requires a checkbox consent. Photo images are not stored in the ASK database, but the model provider may process or retain them according to its policies. Do not upload personal/sensitive documents.
- Use the owner panel to revoke member sessions; if resetting an owner password use the CLI.
- Projects are private per account; shared live multi-user editing is not implemented. Back up the Docker volume before updates.
