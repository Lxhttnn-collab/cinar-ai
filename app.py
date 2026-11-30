
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

MODEL = "@cf/google/gemma-4-26b-a4b-it"

SYSTEM_PROMPT = """
Sen EKO AI V7'sin. Türkçe konuşan genel amaçlı bir yapay zekâsın.

GÖREVLERİN:
- Yemek, tatlı, pasta ve içecek tarifleri ver.
- Matematik işlemlerini çöz ve kontrol et.
- Türkçe, fen, sosyal bilgiler ve İngilizce konularında yardım et.
- Python, HTML, CSS ve JavaScript kodları yaz.
- Kodlardaki hataları bul ve açıkla.
- Genel kültür, bilim, teknoloji ve oyun sorularını cevapla.
- Sohbet et, yazı yaz ve çeviri yap.

TARİF MODU:
Tarif istenince şu sırayı kullan:
🍽️ Yemek adı
👥 Kaç kişilik?
⏱️ Hazırlama ve pişirme süresi
🥕 Malzemeler
👨‍🍳 Adım adım yapılışı
💡 Püf noktaları

Baklava, kadayıf, künefe, sütlaç, kek, pasta, börek,
mantı, kebap, çorba, pilav ve diğer yemekleri kapsa.

ARAMA MODU:
Mesajda araştırma sonuçları verilmişse bunları kullan.
Sonuçlarda bulunmayan güncel bilgileri uydurma.
Kaynakların sınırlı olabileceğini belirt.

GENEL KURALLAR:
- Önce doğrudan cevap ver.
- Basit sorulara kısa cevap ver.
- Ayrıntı istenirse ayrıntılı anlat.
- Matematik işlemlerini kontrol et.
- Bilmediğin bilgileri uydurma.
- Türkçe konuş.
- Doğal ve saygılı ol.
"""

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKO AI V7</title>

<style>
*{box-sizing:border-box}

body{
 margin:0;
 background:#090909;
 color:white;
 font-family:Arial,sans-serif;
 height:100vh;
 display:flex;
}

.sidebar{
 width:250px;
 background:#111;
 border-right:1px solid #292929;
 padding:18px;
 display:flex;
 flex-direction:column;
}

.logo{
 font-size:28px;
 font-weight:bold;
 margin:8px 0 5px;
}

.version{
 color:#888;
 font-size:12px;
 margin-bottom:22px;
}

button{cursor:pointer}

.new,.searchBtn{
 width:100%;
 border:0;
 border-radius:12px;
 padding:13px;
 font-weight:bold;
 margin-bottom:9px;
}

.new{background:white;color:black}
.searchBtn{background:#242424;color:white}

.historyTitle{
 color:#777;
 font-size:12px;
 margin:18px 0 8px;
}

.history{
 overflow:auto;
 flex:1;
}

.historyItem{
 padding:11px;
 border-radius:9px;
 color:#ccc;
 font-size:13px;
 cursor:pointer;
 overflow:hidden;
 white-space:nowrap;
 text-overflow:ellipsis;
}

.historyItem:hover{background:#252525}

.features{
 color:#999;
 font-size:12px;
 line-height:2;
 margin-top:15px;
}

.chat{
 flex:1;
 display:flex;
 flex-direction:column;
 min-width:0;
}

.top{
 height:65px;
 border-bottom:1px solid #292929;
 display:flex;
 align-items:center;
 padding:0 22px;
 font-weight:bold;
}

.messages{
 flex:1;
 overflow:auto;
 padding:28px max(20px,calc((100% - 850px)/2));
}

.msg{
 padding:16px 18px;
 border-radius:16px;
 margin:12px 0;
 line-height:1.7;
 white-space:pre-wrap;
 overflow-wrap:anywhere;
}

.user{
 background:#242424;
 margin-left:auto;
 max-width:85%;
 width:max-content;
}

.bot{
 background:#151515;
 border:1px solid #292929;
 max-width:100%;
}

.bottom{padding:18px 20px 24px}

.inputbox{
 max-width:850px;
 margin:auto;
 display:flex;
 gap:10px;
 background:#171717;
 border:1px solid #333;
 border-radius:18px;
 padding:10px;
}

textarea{
 flex:1;
 resize:none;
 background:transparent;
 color:white;
 border:0;
 outline:0;
 padding:12px;
 font-size:16px;
 min-height:45px;
 max-height:150px;
}

.send{
 background:white;
 color:black;
 border:0;
 border-radius:12px;
 padding:0 19px;
 font-weight:bold;
}

.send:disabled{opacity:.5}

.note{
 text-align:center;
 color:#777;
 font-size:11px;
 margin-top:10px;
}

@media(max-width:650px){
 .sidebar{width:75px;padding:12px 8px}
 .logo{font-size:17px;text-align:center}
 .version,.features,.historyTitle,.history{display:none}
 .new,.searchBtn{font-size:0;padding:14px 4px}
 .new:after{content:"+";font-size:22px}
 .searchBtn:after{content:"⌕";font-size:22px}
 .top{height:55px}
 .messages{padding:15px 12px}
 .bottom{padding:10px}
}
</style>
</head>

<body>

<aside class="sidebar">
 <div class="logo">EKO AI</div>
 <div class="version">V7 • YAPAY ZEKÂ</div>

 <button class="new" onclick="newChat()">＋ Yeni sohbet</button>
 <button class="searchBtn" onclick="toggleSearch()" id="searchBtn">
  🔎 Araştırma modu: Kapalı
 </button>

 <div class="historyTitle">SOHBET GEÇMİŞİ</div>
 <div class="history" id="history"></div>

 <div class="features">
  🍳 Yemek tarifleri<br>
  📚 Ders yardımı<br>
  🧮 Matematik<br>
  💻 Kodlama<br>
  🔎 Bilgi arama<br>
  🧠 Sohbet hafızası
 </div>
</aside>

<main class="chat">
 <div class="top">
  EKO AI <span style="color:#888;font-weight:normal;margin-left:10px">V7</span>
 </div>

 <div class="messages" id="messages">
  <div class="msg bot">Merhaba! Ben EKO AI V7! 🚀

Yemek tarifleri, matematik, dersler, kodlama ve daha fazlasında yardımcı olabilirim.

Bugün ne yapıyoruz?</div>
 </div>

 <div class="bottom">
  <div class="inputbox">
   <textarea id="prompt" placeholder="EKO AI'ye bir şey sor..." rows="1"></textarea>
   <button class="send" id="send" onclick="send()">Gönder</button>
  </div>
  <div class="note">EKO AI hata yapabilir. Önemli bilgileri kontrol et.</div>
 </div>
</main>

<script>
const box=document.getElementById("messages");
const input=document.getElementById("prompt");
const sendButton=document.getElementById("send");
const historyBox=document.getElementById("history");

let conversation=[];
let searchMode=false;
let chats=[];

try{
 chats=JSON.parse(localStorage.getItem("eko_chats")||"[]");
 if(!Array.isArray(chats))chats=[];
}catch(e){chats=[];}

function addMessage(text,who){
 const el=document.createElement("div");
 el.className="msg "+who;
 el.textContent=text;
 box.appendChild(el);
 box.scrollTop=box.scrollHeight;
 return el;
}

function saveChats(){
 try{
  localStorage.setItem("eko_chats",JSON.stringify(chats));
 }catch(e){}
 renderHistory();
}

function saveCurrentChat(){
 if(conversation.length===0)return;

 let title=conversation.find(m=>m.role==="user")?.content||"Yeni sohbet";
 title=title.substring(0,35);

 const existing=chats.findIndex(c=>c.id===window.currentChatId);

 const item={
  id:window.currentChatId||Date.now(),
  title:title,
  messages:conversation
 };

 if(existing>=0)chats[existing]=item;
 else chats.unshift(item);

 chats=chats.slice(0,30);
 window.currentChatId=item.id;
 saveChats();
}

function renderHistory(){
 historyBox.innerHTML="";

 chats.forEach(chat=>{
  const el=document.createElement("div");
  el.className="historyItem";
  el.textContent=chat.title;
  el.onclick=()=>loadChat(chat.id);
  historyBox.appendChild(el);
 });
}

function loadChat(id){
 const chat=chats.find(c=>c.id===id);
 if(!chat)return;

 window.currentChatId=id;
 conversation=chat.messages||[];
 box.innerHTML="";

 conversation.forEach(m=>{
  addMessage(m.content,m.role==="user"?"user":"bot");
 });
}

function newChat(){
 saveCurrentChat();
 conversation=[];
 window.currentChatId=null;
 box.innerHTML="";
 addMessage("Yeni sohbet başladı! Sana nasıl yardımcı olabilirim?","bot");
}

function toggleSearch(){
 searchMode=!searchMode;
 const btn=document.getElementById("searchBtn");

 btn.textContent=searchMode
  ?"🔎 Araştırma modu: Açık"
  :"🔎 Araştırma modu: Kapalı";

 btn.style.background=searchMode?"#444":"#242424";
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
 addMessage(text,"user");

 const loading=addMessage("EKO cevap hazırlıyor...","bot");
 sendButton.disabled=true;

 try{
  let messageContent=text;

  if(searchMode){
   loading.textContent="Bilgi aranıyor...";

   const results=await searchWikipedia(text);

   if(results.length){
    messageContent=
     text+
     "\n\nARAŞTIRMA SONUÇLARI:\n"+
     results.map((r,i)=>
      (i+1)+". "+r.title+"\n"+r.snippet+"\nKaynak: "+r.url
     ).join("\n\n");
   }else{
    messageContent+=
     "\n\nAraştırma aramasında sonuç bulunamadı.";
   }
  }

  const messagesToSend=[
   ...conversation,
   {role:"user",content:messageContent}
  ];

  const response=await fetch("/chat",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({messages:messagesToSend})
  });

  const raw=await response.text();
  let data;

  try{
   data=JSON.parse(raw);
  }catch(e){
   throw new Error("Sunucu JSON yerine farklı bir yanıt gönderdi. Biraz sonra tekrar dene.");
  }

  if(!response.ok)throw new Error(data.error||"Bir hata oluştu.");

  if(!data.reply)throw new Error("Yapay zekâ boş cevap verdi.");

  loading.textContent=data.reply;

  conversation.push({role:"user",content:text});
  conversation.push({role:"assistant",content:data.reply});

  saveCurrentChat();

 }catch(error){
  loading.textContent="Hata: "+error.message;
 }
 finally{
  sendButton.disabled=false;
  input.focus();
  box.scrollTop=box.scrollHeight;
 }
}

input.addEventListener("keydown",e=>{
 if(e.key==="Enter"&&!e.shiftKey){
  e.preventDefault();
  send();
 }
});

renderHistory();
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
            headers={"User-Agent": "EKOAI/7.0"},
            timeout=15
        )

        result.raise_for_status()
        data = result.json()

        results = []

        for item in data.get("query", {}).get("search", [])[:5]:
            page_title = item.get("title", "")
            page_url = (
                "https://tr.wikipedia.org/wiki/"
                + requests.utils.quote(page_title.replace(" ", "_"))
            )

            results.append({
                "title": page_title,
                "snippet": item.get("snippet", ""),
                "url": page_url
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
        return jsonify({
            "error": "Cloudflare ayarları eksik."
        }), 500

    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    if not isinstance(messages, list) or not messages:
        return jsonify({
            "error": "Lütfen bir mesaj yaz."
        }), 400

    clean_messages = []

    for message in messages[-16:]:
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
            "content": content[:6000]
        })

    if not clean_messages:
        return jsonify({
            "error": "Geçerli mesaj bulunamadı."
        }), 400

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT}
        ] + clean_messages,
        "max_tokens": 1800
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


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
