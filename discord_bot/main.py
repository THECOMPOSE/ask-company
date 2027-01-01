"""Discord slash-command client restricted to configured owner IDs."""
import asyncio, json, urllib.request, urllib.error
import discord
from discord import app_commands
from ixad import config

BASE=config.env("IXAD_API_URL",f"http://127.0.0.1:{config.PORT}").rstrip("/")
BOT_TOKEN=config.env("DISCORD_BOT_TOKEN")
ACCOUNT_TOKEN=config.env("DISCORD_ASK_ACCOUNT_TOKEN")
DEFAULT_PROVIDER=config.env("ASK_DEFAULT_PROVIDER","auto")
OWNER_IDS={int(x.strip()) for x in config.env("DISCORD_OWNER_IDS").split(",") if x.strip()}
GUILD=config.env("DISCORD_GUILD_ID")
if ACCOUNT_TOKEN and len(OWNER_IDS)!=1:raise SystemExit("A hosted Discord bot must be restricted to a single Discord owner ID for account privacy.")
if not BOT_TOKEN or not OWNER_IDS:
    raise SystemExit("Configure DISCORD_BOT_TOKEN and DISCORD_OWNER_IDS in .env first.")

def request(path,method="GET",data=None):
    headers={}
    if ACCOUNT_TOKEN or config.TOKEN: headers["Authorization"]="Bearer "+(ACCOUNT_TOKEN or config.TOKEN)
    if data is not None: headers["Content-Type"]="application/json"
    req=urllib.request.Request(BASE+"/api/"+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=(config.LOCAL_TIMEOUT+config.TIMEOUT)+30) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        try: msg=json.load(e).get("error","Backend error.")
        except Exception: msg=f"Backend HTTP {e.code}"
        raise RuntimeError(msg) from e
    except OSError as e:
        raise RuntimeError("Cannot connect to IXAD backend.") from e

async def api(*args): return await asyncio.to_thread(request,*args)

class Client(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.none())
        self.tree=app_commands.CommandTree(self)
    async def setup_hook(self):
        if GUILD:
            guild=discord.Object(id=int(GUILD))
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()
        print("IXAD Discord slash commands synced.")

client=Client()
sessions={}
locks={}

async def allowed(i):
    if i.user.id not in OWNER_IDS:
        await i.response.send_message("This private IXAD bot is restricted.",ephemeral=True)
        return False
    return True

async def respond(i,text):
    text=str(text)
    for start in range(0,max(1,len(text)),1800):
        await i.followup.send(text[start:start+1800] or "(Empty reply)",ephemeral=True,allowed_mentions=discord.AllowedMentions.none())

@client.tree.command(name="ask",description="Talk privately to ASK")
@app_commands.describe(message="Your message",mode="Agent mode",provider="AI provider")
@app_commands.choices(mode=[app_commands.Choice(name=k,value=k) for k in config.MODES],provider=[app_commands.Choice(name=x,value=x) for x in ("auto","local","cloud")])
async def ask(i: discord.Interaction,message:str,mode:str="NEXUS",provider:str=DEFAULT_PROVIDER):
    if not await allowed(i): return
    await i.response.defer(ephemeral=True,thinking=True)
    async with locks.setdefault(i.user.id,asyncio.Lock()):
        try:
            cid=sessions.get(i.user.id)
            if cid:
                try: await api("conversations/"+cid)
                except RuntimeError: cid=None
            if not cid:
                all_chats=await api("conversations")
                # A Discord-labelled conversation can be opened in web/desktop.
                marker="Discord "+str(i.user.id)
                cid=next((c["id"] for c in all_chats if c["title"]==marker),None)
                if not cid:
                    cid=(await api("conversations","POST",{"mode":mode,"title":marker}))["id"]
                sessions[i.user.id]=cid
            out=await api("chat","POST",{"conversation_id":cid,"mode":mode,"provider":provider,"message":message})
            await respond(i,out["answer"]+"\n\n— "+out["provider"].upper())
        except RuntimeError as e: await respond(i,str(e))

@client.tree.command(name="remember",description="Save a shared memory")
async def remember(i:discord.Interaction,note:str):
    if not await allowed(i): return
    await i.response.defer(ephemeral=True)
    try:
        out=await api("memories","POST",{"content":note})
        await respond(i,"Memory saved. ID: "+out["id"])
    except RuntimeError as e: await respond(i,str(e))

@client.tree.command(name="memories",description="List your shared memories")
async def memories(i:discord.Interaction):
    if not await allowed(i): return
    await i.response.defer(ephemeral=True)
    try:
        notes=await api("memories")
        await respond(i,"\n\n".join(m["id"]+"\n"+m["content"] for m in notes) or "No memories saved.")
    except RuntimeError as e: await respond(i,str(e))

@client.tree.command(name="forget",description="Delete a memory using its ID")
async def forget(i:discord.Interaction,memory_id:str):
    if not await allowed(i): return
    await i.response.defer(ephemeral=True)
    try:
        await api("memories/"+memory_id,"DELETE")
        await respond(i,"Memory deleted.")
    except RuntimeError as e: await respond(i,str(e))

@client.tree.command(name="newchat",description="Start a fresh Discord conversation")
async def newchat(i:discord.Interaction):
    if not await allowed(i): return
    await i.response.defer(ephemeral=True)
    async with locks.setdefault(i.user.id,asyncio.Lock()):
        try:
            marker="Discord "+str(i.user.id)
            sessions[i.user.id]=(await api("conversations","POST",{"mode":"NEXUS","title":marker}))["id"]
            await respond(i,"New conversation ready.")
        except RuntimeError as e: await respond(i,str(e))

@client.tree.command(name="projects",description="List your ASK projects")
async def projects(i:discord.Interaction):
    if not await allowed(i):return
    await i.response.defer(ephemeral=True)
    try:await respond(i,"\n".join(await api("projects")) or "No projects yet.")
    except RuntimeError as e:await respond(i,str(e))
@client.tree.command(name="draftcode",description="Create an AI code draft for review in the web workspace")
async def draftcode(i:discord.Interaction,project:str,brief:str):
    if not await allowed(i):return
    await i.response.defer(ephemeral=True,thinking=True)
    try:
        result=await api("workspace/draft","POST",{"project":project,"prompt":brief,"provider":DEFAULT_PROVIDER})
        await respond(i,"Draft ready: "+result["summary"]+"\nOpen the project in ASK and refresh pending drafts to review and approve. No files have been written.")
    except RuntimeError as e:await respond(i,str(e))

@client.tree.command(name="ixadstatus",description="Show IXAD connection status")
async def status(i:discord.Interaction):
    if not await allowed(i): return
    await i.response.defer(ephemeral=True)
    try:
        s=await api("status")
        await respond(i,"Connected · Local: "+s["local_model"]+" · Cloud configured: "+str(s["cloud_configured"]))
    except RuntimeError as e: await respond(i,str(e))

if __name__=="__main__": client.run(BOT_TOKEN,log_handler=None)
