"use strict";
const $=id=>document.getElementById(id);
const modes={
 NEXUS:["General assistant","◉","Everyday help"],STUDIO:["Music production","♫","Music & FL Studio"],CREATOR:["Content creation","▷","Videos & streaming"],DEV:["Development","⌘","Code & apps"],VISION:["Design","◇","Branding & visuals"],COMMAND:["Task planning","⊞","Plans & projects"],ARCHIVE:["Personal knowledge","▤","Notes & memory"],RESEARCH:["Research planning","⌕","Explore & learn"]
};
let cid=null, busy=false, curView="home", token=sessionStorage.getItem("ixad-key")||"", speakReplies=localStorage.getItem("ixad-read")==="true", recognition=null, toastTimer=null;
let selection=localStorage.getItem("ixad-mode")||"NEXUS";
if(!modes[selection]) selection="NEXUS";
const el=(tag,cls,text)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined)x.textContent=text;return x;};
function toast(text){$("toast").textContent=text;$("toast").hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$("toast").hidden=true,3600);}
function showError(text=""){$("error").textContent=text;$("error").hidden=!text;}
async function api(path,method="GET",body){
 const headers={};if(token)headers.Authorization="Bearer "+token;
 const opts={method,headers};if(body!==undefined){headers["Content-Type"]="application/json";opts.body=JSON.stringify(body);}
 let res;try{res=await fetch("/api/"+path,opts);}catch(_){throw Error("Cannot reach the IXAD backend. Start the server and try again.");}
 const data=await res.json();
 if(!res.ok){if(res.status===401){showView("settings");}throw Error(data.error||"Request failed.");}
 return data;
}
function chooseMode(mode){selection=mode;localStorage.setItem("ixad-mode",mode);$("mode").value=mode;document.querySelectorAll(".mode-card").forEach(x=>x.classList.toggle("selected",x.dataset.mode===mode));}
function showView(view){curView=view;for(const v of ["home","chat","projects","vision","admin","memory","settings"]){$(v+"View").hidden=v!==view;document.querySelector('[data-view="'+v+'"]').classList.toggle("active",v===view);}
 $("viewTitle").textContent={home:"Studio",chat:"Assistant",projects:"Projects",vision:"Photo help",admin:"Owner panel",memory:"Memory",settings:"Settings"}[view];$("viewSubtitle").textContent={home:"Your creative workspace",chat:"Your personal assistant",projects:"Build & review",vision:"Learn from images",admin:"Family administration",memory:"Shared knowledge",settings:"Connection & preferences"}[view];$("deleteChat").hidden=view!=="chat"||!cid;closeMenu();if(view==="memory") refreshMemories().catch(e=>toast(e.message));if(typeof workspaceView==="function")workspaceView(view);}
function closeMenu(){$("sidebar").classList.remove("open");$("shade").classList.remove("open");}
function setBusy(x){busy=x;$("send").disabled=x;$("newChat").disabled=x;$("deleteChat").disabled=x;$("mode").disabled=x;$("provider").disabled=x;document.querySelectorAll(".history-item,.mode-card").forEach(b=>b.disabled=x);$("send").textContent=x?"…":"↑";}
function scrollBottom(){$("timeline").scrollTop=$("timeline").scrollHeight;}
function message(role,text,provider){
 $("welcome").hidden=true;const wrap=el("article","msg"+(role==="user"?" mine":""));
 if(role!=="user")wrap.append(el("div","avatar","I."));
 const body=el("div","msg-body");if(role!=="user"){const meta=el("div","msg-meta","ASK");if(provider)meta.append(el("span","provider-badge",provider.toUpperCase()));body.append(meta);}
 body.append(el("div","msg-text",text));if(role!=="user"){const actions=el("div","msg-actions");const copy=el("button","tool","Copy");copy.onclick=async()=>{try{await navigator.clipboard.writeText(text);toast("Copied");}catch(_){toast("Clipboard unavailable. Select and copy the text.");}};const listen=el("button","tool","Listen");listen.onclick=()=>say(text);actions.append(copy,listen);body.append(actions);}
 wrap.append(body);$("messages").append(wrap);scrollBottom();return wrap;
}
function say(text){if(!("speechSynthesis" in window)){toast("Speech playback isn't supported here.");return;}speechSynthesis.cancel();const utterance=new SpeechSynthesisUtterance(text.slice(0,12000));utterance.lang=$("language").value;speechSynthesis.speak(utterance);}
function renderConversation(c){$("messages").replaceChildren();cid=c?c.id:null;$("welcome").hidden=!!(c&&c.messages.length);if(c){chooseMode(c.mode);for(const m of c.messages)message(m.role,m.content,m.provider);} $("deleteChat").hidden=!cid||curView!=="chat";document.querySelectorAll(".history-item").forEach(b=>b.classList.toggle("active",b.dataset.id===cid));}
async function refreshHistory(){const list=await api("conversations");$("history").replaceChildren();$("historyCount").textContent=list.length;$("statChats").textContent=list.length;for(const c of list){const b=el("button","history-item"+(c.id===cid?" active":""),c.title);b.dataset.id=c.id;b.disabled=busy;b.onclick=async()=>{if(busy)return;try{renderConversation(await api("conversations/"+c.id));showView("chat");}catch(e){toast(e.message);}};$("history").append(b);}return list;}
let familySession={family:false,terminal_enabled:true};
async function connect(){try{familySession=await api("session");$("accountCard").hidden=!familySession.family;$("accessRow").hidden=familySession.family;$("accessLabel").hidden=familySession.family;$("adminNav").hidden=familySession.role!=="owner";$("loginForm").hidden=!!familySession.user;$("logoutButton").hidden=!familySession.user;$("accountStatus").textContent=familySession.user?"Signed in as "+familySession.user+" ("+familySession.role+")":"Sign in to your private workspace.";if(familySession.family&&!familySession.user){showView("settings");$("connLabel").textContent="Sign in required";$("connDetail").textContent="Family account";return;}const s=await api("status");if(!localStorage.getItem("ixad-provider")&&["auto","cloud","local"].includes(s.default_provider))$("provider").value=s.default_provider;$("statusDot").classList.add("online");$("connLabel").textContent="Connected";$("connDetail").textContent="Shared backend online";$("serverInfo").textContent="Local: "+s.local_model+" · Cloud: "+(s.cloud_configured?s.cloud_model:"not configured")+" · Auto cloud fallback: "+(s.auto_cloud?"enabled":"disabled");$("providerHint").textContent=s.auto_cloud?"Local-first, cloud fallback":"Local-first routing";await refreshHistory();await refreshMemories();checkHealth();}catch(e){$("statusDot").classList.remove("online");$("connLabel").textContent="Not connected";$("connDetail").textContent=e.message;$("serverInfo").textContent=e.message;}}
async function refreshMemories(){const list=await api("memories");$("statMemory").textContent=list.length;$("memoryList").replaceChildren();if(!list.length)$("memoryList").append(el("p","sub","No saved memories yet."));for(const m of list){const row=el("div","memory-item");const content=el("div");content.append(el("p",null,m.content),el("small",null,new Date(m.created_at).toLocaleDateString()));const btn=el("button",null,"Delete");btn.onclick=async()=>{try{await api("memories/"+m.id,"DELETE");await refreshMemories();toast("Memory deleted.");}catch(e){toast(e.message);}};row.append(content,btn);$("memoryList").append(row);}}
for(const [key,data] of Object.entries(modes)){
 const opt=el("option",null,key);opt.value=key;$("mode").append(opt);
 const card=el("button","mode-card");card.type="button";card.dataset.mode=key;card.classList.add("agent-"+key.toLowerCase());card.append(el("span","mode-icon",data[1]),el("strong",null,key),el("small",null,data[2]),el("span","agent-arrow","↗"));card.onclick=()=>startAgent(key);$("modeGrid").append(card);
}
chooseMode(selection);
$("mode").onchange=()=>chooseMode($("mode").value);
$("provider").value=localStorage.getItem("ixad-provider")||"auto";
$("provider").onchange=()=>{localStorage.setItem("ixad-provider",$("provider").value);};
$("newChat").onclick=()=>{if(busy)return;renderConversation(null);showView("chat");showError();$("prompt").value="";$("prompt").focus();};
$("deleteChat").onclick=async()=>{if(!cid||busy||!confirm("Delete this conversation permanently?"))return;try{await api("conversations/"+cid,"DELETE");renderConversation(null);await refreshHistory();toast("Conversation deleted.");}catch(e){toast(e.message);}};
document.querySelectorAll(".nav").forEach(b=>b.onclick=()=>showView(b.dataset.view));
$("menu").onclick=()=>{$("sidebar").classList.add("open");$("shade").classList.add("open");};$("closeSidebar").onclick=closeMenu;$("shade").onclick=closeMenu;
$("prompt").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();$("chatForm").requestSubmit();}});
$("chatForm").onsubmit=async e=>{e.preventDefault();const prompt=$("prompt").value.trim();if(!prompt||busy)return;showError();setBusy(true);let pending=null;try{
 if(!cid){cid=(await api("conversations","POST",{mode:selection})).id;$("deleteChat").hidden=false;}
 message("user",prompt);pending=message("assistant","Thinking…");$("prompt").value="";
 const result=await api("chat","POST",{conversation_id:cid,mode:selection,provider:$("provider").value,message:prompt});
 pending.remove();pending=null;message("assistant",result.answer,result.provider);if(speakReplies)say(result.answer);
 try{await refreshHistory();}catch(_){toast("Reply saved, but history refresh failed.");}
 }catch(err){if(pending){pending.remove();$("messages").lastElementChild?.remove();}$("prompt").value=prompt;$("welcome").hidden=$("messages").children.length>0;showError(err.message);toast(err.message);}
 finally{setBusy(false);scrollBottom();}
};
$("memoryForm").onsubmit=async e=>{e.preventDefault();try{await api("memories","POST",{content:$("memoryInput").value});$("memoryInput").value="";await refreshMemories();toast("Saved to shared memory.");}catch(e){toast(e.message);}};
$("accessKey").value=token;$("saveKey").onclick=()=>{token=$("accessKey").value.trim();sessionStorage.setItem("ixad-key",token);connect();};
$("exportData").onclick=async()=>{try{const data=await api("export");const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=el("a");a.href=url;a.download="ask-backup.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){toast(e.message);}};
$("language").value=localStorage.getItem("ixad-language")||"en-US";$("language").onchange=()=>localStorage.setItem("ixad-language",$("language").value);
function updateRead(){$("readToggle").textContent="♬ Read: "+(speakReplies?"on":"off");$("readToggle").setAttribute("aria-pressed",String(speakReplies));}updateRead();
$("readToggle").onclick=()=>{speakReplies=!speakReplies;localStorage.setItem("ixad-read",String(speakReplies));updateRead();if(!speakReplies&&"speechSynthesis"in window)speechSynthesis.cancel();};
$("mic").onclick=()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){toast("Voice input unavailable. Try Chrome or Edge on a supported secure origin.");return;}if(recognition){recognition.stop();return;}recognition=new SR();recognition.lang=$("language").value;recognition.interimResults=false;recognition.onstart=()=>{document.body.classList.add("listening");$("mic").textContent="■ Listening";$("mic").setAttribute("aria-pressed","true");};recognition.onresult=e=>{const text=e.results[0][0].transcript;const normalized=text.toLowerCase().trim().replace(/[.!?]$/,"");if(normalized==="new conversation"||normalized==="new chat")$("newChat").click();else if(normalized==="open memory")showView("memory");else if(normalized==="open settings")showView("settings");else if(normalized==="send message")$("chatForm").requestSubmit();else{$("prompt").value+=($("prompt").value?" ":"")+text;}};recognition.onerror=e=>toast("Voice input: "+e.error);recognition.onend=()=>{document.body.classList.remove("listening");recognition=null;$("mic").textContent="◉ Speak";$("mic").setAttribute("aria-pressed","false");};try{recognition.start();}catch(e){recognition=null;toast(e.message);}};
function startAgent(mode,prompt=""){if(busy){showView("chat");return;}renderConversation(null);chooseMode(mode);showView("chat");showError();$("prompt").value=prompt;$("prompt").focus();}
const quick=[
 ["CREATOR","Plan a YouTube video","Build a title, description and editing plan.","Help me plan a YouTube video about "],
 ["STUDIO","Make a new track","From melody ideas to production workflow.","Help me plan an original song with "],
 ["DEV","Build an app","Turn an idea into a working development plan.","Help me build an app that "],
 ["VISION","Create a brand","Visual direction, palette and creative assets.","Help me design a brand for "]
];
for(const [mode,title,detail,prompt] of quick){const b=el("button","quick-card");b.append(el("span","quick-icon",modes[mode][1]),el("div","quick-copy"));b.lastChild.append(el("strong",null,title),el("small",null,detail));b.append(el("span","quick-arrow","↗"));b.onclick=()=>startAgent(mode,prompt);$("quickGrid").append(b);const pill=el("button","tool",title);pill.onclick=()=>{chooseMode(mode);$("prompt").value=prompt;$("prompt").focus();};$("chatPills").append(pill);}
$("heroChat").onclick=()=>startAgent("NEXUS");
$("heroVoice").onclick=()=>{startAgent("NEXUS");$("mic").click();};
async function checkHealth(){ $("checkHealth").disabled=true;$("healthDetail").textContent="Checking local model…";try{const r=await api("health");$("modelState").textContent=r.ready?"Ready":(r.reachable?"Model missing":"Offline");$("modelName").textContent=r.model;$("healthDetail").textContent=r.detail;$("orbLabel").textContent=r.ready?"LOCAL AI READY":"MODEL CHECK NEEDED";}catch(e){$("modelState").textContent="Unknown";$("healthDetail").textContent=e.message;}finally{$("checkHealth").disabled=false;}}
$("checkHealth").onclick=checkHealth;
if("serviceWorker"in navigator&&window.isSecureContext)navigator.serviceWorker.register("/sw.js").catch(()=>{});
$("loginForm").onsubmit=async e=>{e.preventDefault();try{const r=await api("login","POST",{username:$("loginName").value,password:$("loginPassword").value});token=r.token;sessionStorage.setItem("ixad-key",token);$("loginPassword").value="";await connect();showView("home");}catch(e){toast(e.message);}};
$("logoutButton").onclick=async()=>{try{await api("logout","POST",{});}catch(_){}sessionStorage.removeItem("ixad-key");location.reload();};
window.addEventListener("DOMContentLoaded",connect);
