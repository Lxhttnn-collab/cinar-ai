
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

MODEL = "@cf/google/gemma-4-26b-a4b-it"

SYSTEM_PROMPT = """
Sen EKO AI V8'sin. Türkçe konuşan genel amaçlı bir yapay zekâsın.

Yemek tarifleri, matematik, okul dersleri, Python, HTML, CSS,
JavaScript, genel kültür, bilim, teknoloji ve günlük sohbet
konularında yardımcı ol.

Tarif istendiğinde:
Yemek adı, kişi sayısı, süre, malzemeler, yapılış ve püf noktaları ver.

Kurallar:
- Önce doğrudan cevap ver.
- Basit sorulara kısa cevap ver.
- Ayrıntı istenirse ayrıntılı anlat.
- Matematik işlemlerini kontrol et.
- Bilmediğin bilgileri uydurma.
- Araştırma sonuçları verilmişse onları kullan.
- Türkçe konuş.
"""

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101010">
<title>EKO AI V8</title>

<style>
:root{
 --bg:#101010;
 --panel:#171717;
 --panel2:#202020;
 --border:#303030;
 --text:#f5f5f5;
 --muted:#999;
 --accent:#fff;
 --accentText:#111;
 --user:#292929;
 --danger:#ff6464;
}

body.light{
 --bg:#f5f5f5;
 --panel:#fff;
 --panel2:#eee;
 --border:#ddd;
 --text:#171717;
 --muted:#777;
 --accent:#171717;
 --accentText:#fff;
 --user:#e8e8e8;
 --danger:#d33;
}

*{box-sizing:border-box}

body{
 margin:0;
 height:100dvh;
 overflow:hidden;
 display:flex;
 background:var(--bg);
 color:var(--text);
 font-family:Arial, sans-serif;
 transition:background .2s,color .2s;
}

button{
 font:inherit;
 cursor:pointer;
}

.sidebar{
 width:270px;
 flex-shrink:0;
 background:var(--panel);
 border-right:1px solid var(--border);
 display:flex;
 flex-direction:column;
 padding:18px 13px;
 transition:width .2s,padding .2s;
 overflow:hidden;
 z-index:5;
}

.sidebar.closed{
 width:0;
 padding-left:0;
 padding-right:0;
 border:0;
}

.brand{
 display:flex;
 align-items:center;
 gap:10px;
 padding:5px 8px 22px;
}

.brandIcon{
 width:38px;
 height:38px;
 display:grid;
 place-items:center;
 border-radius:12px;
 background:var(--accent);
 color:var(--accentText);
 font-size:19px;
 font-weight:bold;
}

.brandName{
 font-size:22px;
 font-weight:800;
 letter-spacing:1px;
}

.brandVersion{
 font-size:10px;
 color:var(--muted);
 margin-top:4px;
}

.sideButton{
 width:100%;
 border:1px solid var(--border);
 background:var(--panel2);
 color:var(--text);
 padding:12px;
 border-radius:12px;
 text-align:left;
 margin-bottom:9px;
 transition:.15s;
}

.sideButton:hover,.iconButton:hover{
 background:var(--border);
}

.sideButton.primary{
 background:var(--accent);
 color:var(--accentText);
 border-color:var(--accent);
 font-weight:bold;
}

.sideLabel{
 color:var(--muted);
 font-size:11px;
 font-weight:bold;
 letter-spacing:1px;
 margin:22px 8px 9px;
}

.history{
 flex:1;
 overflow-y:auto;
 min-height:0;
}

.historyItem{
 display:flex;
 align-items:center;
 gap:5px;
 padding:10px;
 border-radius:10px;
 color:var(--text);
 font-size:13px;
 margin-bottom:4px;
 cursor:pointer;
}

.historyItem:hover,.historyItem.active{
 background:var(--panel2);
}

.historyName{
 flex:1;
 overflow:hidden;
 white-space:nowrap;
 text-overflow:ellipsis;
}

.deleteChat{
 border:0;
 background:transparent;
 color:var(--muted);
 padding:5px;
 border-radius:6px;
}

.deleteChat:hover{color:var(--danger)}

.sidebarBottom{
 border-top:1px solid var(--border);
 padding-top:12px;
}

.main{
 flex:1;
 min-width:0;
 display:flex;
 flex-direction:column;
 height:100%;
}

.topbar{
 height:64px;
 flex-shrink:0;
 display:flex;
 align-items:center;
 justify-content:space-between;
 padding:0 20px;
 border-bottom:1px solid var(--border);
 background:var(--bg);
}

.topLeft,.topRight{
 display:flex;
 align-items:center;
 gap:10px;
}

.topTitle{
 font-weight:bold;
 font-size:16px;
}

.versionTag{
 font-size:11px;
 color:var(--muted);
}

.iconButton{
 width:38px;
 height:38px;
 border:1px solid var(--border);
 background:var(--panel);
 color:var(--text);
 border-radius:11px;
 display:grid;
 place-items:center;
 font-size:17px;
}

.status{
 color:#69c98b;
 font-size:11px;
 display:flex;
 align-items:center;
 gap:6px;
}

.statusDot{
 width:7px;
 height:7px;
 border-radius:50%;
 background:#69c98b;
}

.messages{
 flex:1;
 overflow-y:auto;
 padding:30px 20px;
 scroll-behavior:smooth;
}

.messageList{
 max-width:850px;
 margin:auto;
}

.welcome{
 text-align:center;
 max-width:650px;
 margin:10vh auto 45px;
}

.welcomeLogo{
 width:70px;
 height:70px;
 border-radius:23px;
 background:var(--accent);
 color:var(--accentText);
 display:grid;
 place-items:center;
 font-size:30px;
 font-weight:bold;
 margin:0 auto 22px;
}

.welcome h1{
 font-size:32px;
 margin:0 0 12px;
}

.welcome p{
 color:var(--muted);
 line-height:1.7;
}

.suggestions{
 display:grid;
 grid-template-columns:repeat(2,minmax(0,1fr));
 gap:10px;
 margin-top:28px;
}

.suggestion{
 border:1px solid var(--border);
 background:var(--panel);
 color:var(--text);
 padding:14px;
 border-radius:13px;
 text-align:left;
 font-size:13px;
}

.suggestion:hover{
 background:var(--panel2);
}

.message{
 display:flex;
 flex-direction:column;
 margin:22px 0;
 max-width:100%;
}

.message.user{align-items:flex-end}
.message.assistant{align-items:flex-start}

.messageHeader{
 font-size:11px;
 color:var(--muted);
 margin:0 5px 7px;
}

.bubble{
 max-width:90%;
 padding:15px 17px;
 border-radius:17px;
 line-height:1.75;
 font-size:14px;
 white-space:pre-wrap;
 overflow-wrap:anywhere;
}

.user .bubble{
 background:var(--user);
 border:1px solid var(--border);
}

.assistant .bubble{
 background:var(--panel);
 border:1px solid var(--border);
}

.messageActions{
 display:flex;
 gap:6px;
 margin:6px 3px 0;
}

.messageActions button{
 border:0;
 background:transparent;
 color:var(--muted);
 padding:5px 8px;
 border-radius:7px;
 font-size:11px;
}

.messageActions button:hover{
 background:var(--panel2);
 color:var(--text);
}

.typing{
 display:flex;
 gap:5px;
 padding:5px 0;
}

.typing span{
 width:7px;
 height:7px;
 border-radius:50%;
 background:var(--muted);
 animation:bounce 1s infinite;
}

.typing span:nth-child(2){animation-delay:.15s}
.typing span:nth-child(3){animation-delay:.3s}

@keyframes bounce{
 0%,60%,100%{transform:translateY(0)}
 30%{transform:translateY(-5px)}
}

.composerArea{
 flex-shrink:0;
 padding:12px 20px 18px;
 background:var(--bg);
}

.composer{
 max-width:850px;
 margin:auto;
 border:1px solid var(--border);
 background:var(--panel);
 border-radius:19px;
 padding:10px;
 display:flex;
 align-items:flex-end;
 gap:9px;
 box-shadow:0 8px 35px #00000012;
}

textarea{
 flex:1;
 min-width:0;
 resize:none;
 max-height:180px;
 min-height:46px;
 border:0;
 outline:0;
 background:transparent;
 color:var(--text);
 font:15px Arial;
 padding:14px 10px;
 line-height:1.5;
}

textarea::placeholder{color:var(--muted)}

.sendButton{
 width:46px;
 height:46px;
 flex-shrink:0;
 border:0;
 border-radius:13px;
 background:var(--accent);
 color:var(--accentText);
 font-size:20px;
 font-weight:bold;
}

.sendButton:disabled{
 opacity:.4;
 cursor:not-allowed;
}

.composerTools{
 max-width:850px;
 margin:9px auto 0;
 display:flex;
 justify-content:space-between;
 align-items:center;
 color:var(--muted);
 font-size:11px;
}

.modeButton{
 border:1px solid var(--border);
 background:var(--panel);
 color:var(--text);
 border-radius:9px;
 padding:7px 10px;
 font-size:11px;
}

.modeButton.active{
 border-color:var(--text);
}

.overlay{
 display:none;
}

@media(max-width:700px){
 .sidebar{
  position:fixed;
  left:0;
  top:0;
  bottom:0;
  width:270px;
  box-shadow:10px 0 40px #0005;
 }
 .sidebar.closed{width:0}
 .overlay.show{
  display:block;
  position:fixed;
  inset:0;
  background:#0008;
  z-index:4;
 }
 .topbar{height:57px;padding:0 12px}
 .messages{padding:16px 12px}
 .composerArea{padding:8px 10px 12px}
 .bubble{max-width:96%;font-size:14px}
 .welcome{margin:7vh auto 30px}
 .welcome h1{font-size:26px}
 .suggestions{grid-template-columns:1fr}
 .status{display:none}
}
</style>
</head>

<body>

<aside class="sidebar" id="sidebar">
 <div class="brand">
  <div class="brandIcon">E</div>
  <div>
   <div class="brandName">EKO AI</div>
   <div class="brandVersion">VERSION 8.0 • PRO</div>
  </div>
 </div>

 <button class="sideButton primary" onclick="newChat()">＋ Yeni sohbet</button>
 <button class="sideButton" onclick="toggleSearch()" id="searchToggle">⌕ Araştırma modu: Kapalı</button>

 <div class="sideLabel">SOHBETLERİN</div>
 <div class="history" id="history"></div>

 <div class="sidebarBottom">
  <button class="sideButton" onclick="toggleTheme()">◐ Tema değiştir</button>
  <button class="sideButton" onclick="clearHistory()">⌫ Tüm geçmişi sil</button>
 </div>
</aside>

<div class="overlay" id="overlay" onclick="closeSidebar()"></div>

<main class="main">
 <header class="topbar">
  <div class="topLeft">
   <button class="iconButton" onclick="toggleSidebar()" title="Menü">☰</button>
   <div class="topTitle">EKO AI</div>
   <div class="versionTag">V8 PRO</div>
  </div>

  <div class="topRight">
   <div class="status"><span class="statusDot"></span> Sistem hazır</div>
   <button class="iconButton" onclick="toggleTheme()" title="Tema">◐</button>
  </div>
 </header>

 <section class="messages" id="messages">
  <div class="messageList" id="messageList">
   <div class="welcome" id="welcome">
    <div class="welcomeLogo">E</div>
    <h1>Merhaba! Ben EKO AI.</h1>
    <p>Bugün ne yapmak istersin? Sorularını sor, fikirlerini paylaş veya birlikte bir şeyler geliştirelim.</p>

    <div class="suggestions">
     <button class="suggestion" onclick="suggest('Bana baklava tarifi ver')">🍰 Baklava tarifi ver</button>
     <button class="suggestion" onclick="suggest('Bana Python öğret')">💻 Python öğrenelim</button>
     <button class="suggestion" onclick="suggest('8. sınıf matematik anlat')">📚 Ders çalışalım</button>
     <button class="suggestion" onclick="suggest('Bana ilginç bilgiler anlat')">🌍 İlginç bilgiler</button>
    </div>
   </div>
  </div>
 </section>

 <footer class="composerArea">
  <div class="composer">
   <textarea id="prompt" rows="1" placeholder="EKO AI'ye mesaj yaz..."></textarea>
   <button class="sendButton" id="send" onclick="send()">↑</button>
  </div>

  <div class="composerTools">
   <button class="modeButton" id="modeButton" onclick="toggleSearch()">⌕ Araştırma: Kapalı</button>
   <span>Enter gönderir · Shift + Enter yeni satır</span>
  </div>
 </footer>
</main>

<script>
const box=document.getElementById("messages");
const list=document.getElementById("messageList");
const input=document.getElementById("prompt");
const sendButton=document.getElementById("send");
const historyBox=document.getElementById("history");
const sidebar=document.getElementById("sidebar");
const overlay=document.getElementById("overlay");

let conversation=[];
let chats=[];
let activeChatId=null;
let searchMode=false;
let controller=null;

try{
 chats=JSON.parse(localStorage.getItem("eko_v8_chats")||"[]");
 if(!Array.isArray(chats))chats=[];
}catch(e){chats=[];}

function saveStorage(){
 try{
  localStorage.setItem("eko_v8_chats",JSON.stringify(chats));
 }catch(e){
  alert("Tarayıcı depolama alanı dolmuş olabilir.");
 }
}

function toggleSidebar(){
 sidebar.classList.toggle("closed");
 if(window.innerWidth<=700){
  overlay.classList.toggle("show",!sidebar.classList.contains("closed"));
 }
}

function closeSidebar(){
 sidebar.classList.add("closed");
 overlay.classList.remove("show");
}

function toggleTheme(){
 document.body.classList.toggle("light");
 localStorage.setItem(
  "eko_v8_theme",
  document.body.classList.contains("light")?"light":"dark"
 );
}

if(localStorage.getItem("eko_v8_theme")==="light"){
 document.body.classList.add("light");
}

function toggleSearch(){
 searchMode=!searchMode;

 const text=searchMode?"⌕ Araştırma: Açık":"⌕ Araştırma: Kapalı";

 document.getElementById("modeButton").textContent=text;
 document.getElementById("searchToggle").textContent=
  searchMode?"⌕ Araştırma modu: Açık":"⌕ Araştırma modu: Kapalı";

 document.getElementById("modeButton").classList.toggle("active",searchMode);
}

function showWelcome(){
 list.innerHTML=`
 <div class="welcome" id="welcome">
  <div class="welcomeLogo">E</div>
  <h1>Merhaba! Ben EKO AI.</h1>
  <p>Bugün ne yapmak istersin? Sorularını sor, fikirlerini paylaş veya birlikte bir şeyler geliştirelim.</p>
  <div class="suggestions">
   <button class="suggestion" onclick="suggest('Bana baklava tarifi ver')">🍰 Baklava tarifi ver</button>
   <button class="suggestion" onclick="suggest('Bana Python öğret')">💻 Python öğrenelim</button>
   <button class="suggestion" onclick="suggest('8. sınıf matematik anlat')">📚 Ders çalışalım</button>
   <button class="suggestion" onclick="suggest('Bana ilginç bilgiler anlat')">🌍 İlginç bilgiler</button>
  </div>
 </div>`;
}

function scrollBottom(){
 box.scrollTop=box.scrollHeight;
}

function addMessage(text,role,loading=false){
 const wrap=document.createElement("div");
 wrap.className="message "+role;

 const header=document.createElement("div");
 header.className="messageHeader";
 header.textContent=role==="user"?"Sen":"EKO AI";

 const bubble=document.createElement("div");
 bubble.className="bubble";

 if(loading){
  bubble.innerHTML='<div class="typing"><span></span><span></span><span></span></div>';
 }else{
  bubble.textContent=text;
 }

 wrap.appendChild(header);
 wrap.appendChild(bubble);

 if(role==="assistant"&&!loading){
  const actions=document.createElement("div");
  actions.className="messageActions";

  const copy=document.createElement("button");
  copy.textContent="▢ Kopyala";
  copy.onclick=()=>{
   navigator.clipboard.writeText(text).then(()=>{
    copy.textContent="✓ Kopyalandı";
    setTimeout(()=>copy.textContent="▢ Kopyala",1300);
   }).catch(()=>{
    copy.textContent="Kopyalanamadı";
   });
  };

  actions.appendChild(copy);
  wrap.appendChild(actions);
 }

 list.appendChild(wrap);
 scrollBottom();

 return bubble;
}

function renderHistory(){
 historyBox.innerHTML="";

 chats.forEach(chat=>{
  const row=document.createElement("div");
  row.className="historyItem"+(chat.id===activeChatId?" active":"");

  const name=document.createElement("div");
  name.className="historyName";
  name.textContent=chat.title||"Yeni sohbet";
  name.onclick=()=>loadChat(chat.id);

  const del=document.createElement("button");
  del.className="deleteChat";
  del.textContent="×";
  del.title="Sohbeti sil";
  del.onclick=(e)=>{
   e.stopPropagation();
   deleteChat(chat.id);
  };

  row.appendChild(name);
  row.appendChild(del);
  historyBox.appendChild(row);
 });
}

function saveCurrentChat(){
 if(!conversation.length)return;

 const first=conversation.find(m=>m.role==="user");
 const title=first?first.content.substring(0,35):"Yeni sohbet";

 if(!activeChatId)activeChatId=Date.now();

 const index=chats.findIndex(c=>c.id===activeChatId);

 const item={
  id:activeChatId,
  title:title,
  messages:conversation
 };

 if(index>=0)chats[index]=item;
 else chats.unshift(item);

 chats=chats.slice(0,40);
 saveStorage();
 renderHistory();
}

function loadChat(id){
 const chat=chats.find(c=>c.id===id);
 if(!chat)return;

 activeChatId=id;
 conversation=chat.messages||[];
 list.innerHTML="";

 conversation.forEach(m=>{
  addMessage(m.content,m.role==="user"?"user":"assistant");
 });

 renderHistory();
 closeSidebar();
}

function deleteChat(id){
 chats=chats.filter(c=>c.id!==id);

 if(activeChatId===id){
  newChat();
 }

 saveStorage();
 renderHistory();
}

function clearHistory(){
 if(!confirm("Bütün kayıtlı sohbetler silinsin mi?"))return;

 chats=[];
 activeChatId=null;
 conversation=[];
 saveStorage();
 renderHistory();
 showWelcome();
}

function newChat(){
 if(controller)controller.abort();

 conversation=[];
 activeChatId=null;
 showWelcome();
 renderHistory();
 closeSidebar();
 sendButton.disabled=false;
 input.focus();
}

function suggest(text){
 input.value=text;
 send();
}

async function searchWikipedia(query){
 const response=await fetch("/search?q="+encodeURIComponent(query));
 const data=await response.json();

 if(!response.ok)throw new Error(data.error||"Arama yapılamadı.");

 return data.results||[];
}

async function send(){
 const text=input.value.trim();
 if(!text||sendButton.disabled)return;

 input.value="";
 input.style.height="46px";

 const welcome=document.getElementById("welcome");
 if(welcome)welcome.remove();

 addMessage(text,"user");

 const loading=addMessage("", "assistant",true);

 sendButton.disabled=true;
 controller=new AbortController();

 try{
  let content=text;

  if(searchMode){
   loading.textContent="Bilgiler aranıyor...";

   const results=await searchWikipedia(text);

   if(results.length){
    content=text+"\n\nAraştırma sonuçları:\n"+
     results.map((r,i)=>
      (i+1)+". "+r.title+"\n"+r.snippet+"\n"+r.url
     ).join("\n\n");
   }else{
    content=text+"\n\nAraştırmada sonuç bulunamadı.";
   }
  }

  const messages=[
   ...conversation,
   {role:"user",content:content}
  ].slice(-12);

  const response=await fetch("/chat",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({messages:messages}),
   signal:controller.signal
  });

  const raw=await response.text();
  let data;

  try{
   data=JSON.parse(raw);
  }catch(e){
   throw new Error("Sunucu geçerli JSON göndermedi. Render Logs bölümünü kontrol et.");
  }

  if(!response.ok){
   throw new Error(data.error||"Sunucu hatası: "+response.status);
  }

  if(!data.reply)throw new Error("EKO AI boş cevap verdi.");

  loading.textContent=data.reply;

  const parent=loading.parentElement;
  const actions=document.createElement("div");
  actions.className="messageActions";

  const copy=document.createElement("button");
  copy.textContent="▢ Kopyala";
  copy.onclick=()=>{
   navigator.clipboard.writeText(data.reply).then(()=>{
    copy.textContent="✓ Kopyalandı";
    setTimeout(()=>copy.textContent="▢ Kopyala",1300);
   });
  };

  actions.appendChild(copy);
  parent.appendChild(actions);

  conversation.push({role:"user",content:text});
  conversation.push({role:"assistant",content:data.reply});

  conversation=conversation.slice(-12);
  saveCurrentChat();

 }catch(error){
  if(error.name==="AbortError"){
   loading.textContent="İstek durduruldu.";
  }else{
   loading.textContent="Hata: "+error.message;
  }
 }finally{
  sendButton.disabled=false;
  controller=null;
  input.focus();
  scrollBottom();
 }
}

input.addEventListener("input",()=>{
 input.style.height="46px";
 input.style.height=Math.min(input.scrollHeight,180)+"px";
});

input.addEventListener("keydown",e=>{
 if(e.key==="Enter"&&!e.shiftKey){
  e.preventDefault();
  send();
 }
});

renderHistory();

if(window.innerWidth>700){
 sidebar.classList.remove("closed");
}else{
 sidebar.classList.add("closed");
}
</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()

    if not query:
        return jsonify({"error": "Arama kelimesi yaz."}), 400

    try:
        result = requests.get(
            "https://tr.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "utf8": 1
            },
            headers={"User-Agent": "EKOAI/8.0"},
            timeout=15
        )

        result.raise_for_status()
        data = result.json()

        results = []

        for item in data.get("query", {}).get("search", [])[:5]:
            title = item.get("title", "")
            snippet = item.get("snippet", "")
            snippet = requests.utils.unquote(snippet)

            import re
            snippet = re.sub("<[^>]*>", "", snippet)

            url = (
                "https://tr.wikipedia.org/wiki/"
                + requests.utils.quote(title.replace(" ", "_"))
            )

            results.append({
                "title": title,
                "snippet": snippet,
                "url": url
            })

        return jsonify({"results": results})

    except requests.Timeout:
        return jsonify({"error": "Arama zaman aşımına uğradı."}), 504

    except Exception:
        app.logger.exception("Search error")
        return jsonify({"error": "Arama sırasında hata oluştu."}), 500


@app.route("/chat", methods=["POST"])
def chat():
    api_key = os.getenv("AI_API_KEY")
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")

    if not api_key or not account_id:
        return jsonify({"error": "Cloudflare ayarları eksik."}), 500

    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "Lütfen bir mesaj yaz."}), 400

    clean_messages = []

    for message in messages[-12:]:
        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str):
            continue

        clean_messages.append({
            "role": role,
            "content": content[:4000]
        })

    if not clean_messages:
        return jsonify({"error": "Geçerli mesaj bulunamadı."}), 400

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT}
        ] + clean_messages,
        "max_tokens": 1200
    }

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/v1/chat/completions"
    )

    try:
        result = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=60
        )

        if result.status_code != 200:
            app.logger.error(
                "Cloudflare error %s: %s",
                result.status_code,
                result.text[:500]
            )

            return jsonify({
                "error": f"Cloudflare API hatası: {result.status_code}"
            }), 502

        response_data = result.json()
        answer = (
            response_data.get("choices", [{}])[0]
            .get("message", {})
            .get("content")
        )

        if not answer:
            return jsonify({
                "error": "Yapay zekâ cevap üretemedi."
            }), 502

        return jsonify({"reply": answer})

    except requests.Timeout:
        return jsonify({
            "error": "Yanıt gecikti. Tekrar dene."
        }), 504

    except Exception:
        app.logger.exception("Chat error")
        return jsonify({
            "error": "Sunucuda bir hata oluştu."
        }), 500


@app.route("/health")
def health():
    return jsonify({"status": "ok", "version": "EKO AI V8"})


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
