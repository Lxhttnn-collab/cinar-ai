
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKO AI V2</title>

<style>
*{box-sizing:border-box}
body{
    margin:0;background:#090909;color:#fff;
    font-family:Arial,sans-serif;height:100vh;
    overflow:hidden
}
button,textarea{font:inherit}
.app{display:flex;height:100vh}

/* SIDEBAR */
.sidebar{
    width:270px;background:#111;
    border-right:1px solid #292929;
    padding:17px;display:flex;
    flex-direction:column;gap:15px;
}
.logo{font-size:25px;font-weight:bold;padding:10px}
.newchat{
    background:#fff;color:#000;border:0;
    padding:13px;border-radius:12px;
    cursor:pointer;font-weight:bold
}
.history-title{color:#888;font-size:13px}
.chat-list{overflow-y:auto;flex:1}
.chat-item{
    display:flex;align-items:center;gap:5px;
    padding:11px;border-radius:10px;
    cursor:pointer;color:#ddd;margin-bottom:5px
}
.chat-item:hover,.chat-item.active{background:#252525}
.chat-name{
    flex:1;overflow:hidden;text-overflow:ellipsis;
    white-space:nowrap;font-size:14px
}
.delete{
    border:0;background:transparent;color:#888;
    cursor:pointer;font-size:17px
}
.delete:hover{color:white}
.sidebar-footer{
    color:#777;font-size:12px;
    border-top:1px solid #292929;padding-top:15px
}

/* MAIN */
.main{
    flex:1;display:flex;
    flex-direction:column;min-width:0
}
.topbar{
    height:65px;border-bottom:1px solid #252525;
    display:flex;align-items:center;
    padding:0 20px;gap:15px
}
.menu-btn{
    display:none;background:transparent;
    color:white;border:0;font-size:23px;cursor:pointer
}
.top-title{font-size:17px;font-weight:bold}
.version{
    margin-left:auto;color:#888;font-size:12px
}
.messages{
    flex:1;overflow-y:auto;
    padding:25px 18px
}
.welcome{
    text-align:center;margin:auto;
    padding-top:15vh;color:#aaa
}
.welcome h1{color:white;font-size:32px}
.welcome p{font-size:15px}
.message{
    max-width:780px;margin:18px auto;
    display:flex;flex-direction:column;
    align-items:flex-start;gap:7px
}
.message.user{align-items:flex-end}
.bubble{
    background:#191919;border:1px solid #292929;
    padding:14px 17px;border-radius:16px;
    line-height:1.65;white-space:pre-wrap;
    overflow-wrap:anywhere;max-width:100%
}
.user .bubble{
    background:#292929;border-color:#383838
}
.copy{
    color:#888;background:transparent;
    border:0;cursor:pointer;font-size:12px;
    padding:4px 8px
}
.copy:hover{color:white}
.typing{color:#aaa;padding:12px}

/* INPUT */
.bottom{
    padding:15px 18px 20px;
    width:100%;max-width:850px;
    margin:0 auto
}
.input-wrap{
    display:flex;gap:10px;
    background:#171717;border:1px solid #333;
    border-radius:17px;padding:10px
}
textarea{
    flex:1;min-width:0;resize:none;
    height:48px;max-height:150px;
    background:transparent;color:white;
    border:0;outline:none;padding:13px;
    font-size:15px
}
.send{
    width:48px;height:48px;border:0;
    border-radius:13px;background:white;
    color:black;cursor:pointer;font-size:20px
}
.send:disabled{opacity:.4;cursor:not-allowed}
.note{
    color:#666;text-align:center;
    font-size:11px;margin-top:10px
}
.overlay{display:none}

@media(max-width:700px){
    .sidebar{
        position:fixed;z-index:5;
        left:-280px;top:0;bottom:0;
        transition:left .2s
    }
    .sidebar.open{left:0}
    .overlay.show{
        display:block;position:fixed;
        inset:0;background:#0009;z-index:4
    }
    .menu-btn{display:block}
    .messages{padding:15px 12px}
    .bottom{padding:10px}
    .welcome h1{font-size:26px}
    .bubble{font-size:14px}
}
</style>
</head>

<body>
<div class="app">

<div class="overlay" id="overlay"></div>

<aside class="sidebar" id="sidebar">
    <div class="logo">⚡ EKO AI</div>
    <button class="newchat" id="newChat">＋ Yeni sohbet</button>
    <div class="history-title">SOHBET GEÇMİŞİ</div>
    <div class="chat-list" id="chatList"></div>
    <div class="sidebar-footer">EKO AI V2 · Yapay zekâ asistanı</div>
</aside>

<main class="main">
    <header class="topbar">
        <button class="menu-btn" id="menuBtn">☰</button>
        <div class="top-title">EKO AI</div>
        <div class="version">V2</div>
    </header>

    <section class="messages" id="messages">
        <div class="welcome" id="welcome">
            <h1>Merhaba! 👋</h1>
            <p>Ben EKO AI. Sana nasıl yardımcı olabilirim?</p>
        </div>
    </section>

    <footer class="bottom">
        <form id="form">
            <div class="input-wrap">
                <textarea id="input"
                placeholder="EKO AI'ye mesaj yaz..."
                required></textarea>
                <button class="send" id="send" type="submit">↑</button>
            </div>
        </form>
        <div class="note">EKO AI bazen yanlış bilgi verebilir. Önemli bilgileri kontrol et.</div>
    </footer>
</main>
</div>

<script>
const $=id=>document.getElementById(id);

let chats=[];
let activeId=null;
let busy=false;

try{
    chats=JSON.parse(localStorage.getItem("eko_v2_chats")||"[]");
    if(!Array.isArray(chats)) chats=[];
}catch(e){chats=[];}

function save(){
    try{
        localStorage.setItem("eko_v2_chats",JSON.stringify(chats));
    }catch(e){
        alert("Tarayıcı depolama alanı dolmuş olabilir.");
    }
}

function currentChat(){
    return chats.find(c=>c.id===activeId);
}

function newChat(){
    const chat={
        id:Date.now().toString()+Math.random().toString(16).slice(2),
        title:"Yeni sohbet",
        messages:[],
        updated:Date.now()
    };
    chats.unshift(chat);
    activeId=chat.id;
    save();
    renderAll();
    closeSidebar();
    $("input").focus();
}

function deleteChat(id){
    if(!confirm("Bu sohbet silinsin mi?"))return;
    chats=chats.filter(c=>c.id!==id);
    if(activeId===id) activeId=null;
    save();
    renderAll();
}

function selectChat(id){
    activeId=id;
    renderAll();
    closeSidebar();
}

function renderList(){
    $("chatList").replaceChildren();

    chats.forEach(chat=>{
        const item=document.createElement("div");
        item.className="chat-item"+(chat.id===activeId?" active":"");

        const name=document.createElement("span");
        name.className="chat-name";
        name.textContent="💬 "+chat.title;

        name.onclick=()=>selectChat(chat.id);

        const del=document.createElement("button");
        del.className="delete";
        del.textContent="×";
        del.title="Sohbeti sil";
        del.onclick=()=>deleteChat(chat.id);

        item.append(name,del);
        $("chatList").append(item);
    });
}

function addMessage(text,role){
    const wrap=document.createElement("div");
    wrap.className="message "+role;

    const bubble=document.createElement("div");
    bubble.className="bubble";
    bubble.textContent=text;

    const copy=document.createElement("button");
    copy.className="copy";
    copy.textContent="Kopyala";
    copy.onclick=async()=>{
        try{
            await navigator.clipboard.writeText(text);
            copy.textContent="Kopyalandı ✓";
            setTimeout(()=>copy.textContent="Kopyala",1200);
        }catch(e){
            copy.textContent="Kopyalanamadı";
        }
    };

    wrap.append(bubble,copy);
    $("messages").append(wrap);
    $("messages").scrollTop=$("messages").scrollHeight;
}

function renderMessages(){
    const area=$("messages");
    area.replaceChildren();

    const chat=currentChat();

    if(!chat || chat.messages.length===0){
        const welcome=document.createElement("div");
        welcome.className="welcome";
        welcome.innerHTML="<h1>Merhaba! 👋</h1><p>Ben EKO AI. Sana nasıl yardımcı olabilirim?</p>";
        area.append(welcome);
        return;
    }

    chat.messages.forEach(m=>addMessage(m.content,m.role));
}

function renderAll(){
    renderList();
    renderMessages();
}

function closeSidebar(){
    $("sidebar").classList.remove("open");
    $("overlay").classList.remove("show");
}

$("newChat").onclick=newChat;

$("menuBtn").onclick=()=>{
    $("sidebar").classList.toggle("open");
    $("overlay").classList.toggle("show");
};

$("overlay").onclick=closeSidebar;

$("input").addEventListener("keydown",e=>{
    if(e.key==="Enter"&&!e.shiftKey){
        e.preventDefault();
        $("form").requestSubmit();
    }
});

$("input").addEventListener("input",()=>{
    $("input").style.height="48px";
    $("input").style.height=Math.min($("input").scrollHeight,150)+"px";
});

$("form").addEventListener("submit",async e=>{
    e.preventDefault();
    if(busy)return;

    const text=$("input").value.trim();
    if(!text)return;

    if(!currentChat())newChat();

    const chat=currentChat();
    chat.messages.push({role:"user",content:text});

    if(chat.title==="Yeni sohbet"){
        chat.title=text.slice(0,32);
    }

    chat.updated=Date.now();
    save();
    renderAll();

    $("input").value="";
    $("input").style.height="48px";
    busy=true;
    $("send").disabled=true;

    const typing=document.createElement("div");
    typing.className="typing";
    typing.textContent="EKO AI yazıyor...";
    $("messages").append(typing);
    $("messages").scrollTop=$("messages").scrollHeight;

    try{
        const response=await fetch("/chat",{
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
                messages:chat.messages.slice(-20)
            })
        });

        const data=await response.json();
        typing.remove();

        if(!response.ok){
            throw new Error(data.error||"Bir hata oluştu.");
        }

        chat.messages.push({
            role:"assistant",
            content:data.reply
        });

        chat.updated=Date.now();
        save();
        renderAll();

    }catch(error){
        typing.remove();
        addMessage("Hata: "+error.message,"bot");
    }finally{
        busy=false;
        $("send").disabled=false;
        $("input").focus();
    }
});

if(chats.length){
    activeId=chats[0].id;
}
renderAll();
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():
    data=request.get_json(silent=True) or {}
    messages=data.get("messages")

    if not isinstance(messages,list) or not messages:
        return jsonify({"error":"Mesaj bulunamadı."}),400

    api_key=os.environ.get("AI_API_KEY","").strip()
    account_id=os.environ.get("CLOUDFLARE_ACCOUNT_ID","").strip()

    if not api_key or not account_id:
        return jsonify({"error":"Cloudflare ayarları eksik."}),503

    api_url=(
        "https://api.cloudflare.com/client/v4/accounts/"
        +account_id
        +"/ai/v1/chat/completions"
    )

    clean_messages=[{
        "role":"system",
        "content":(
            "Sen EKO AI adlı yardımcı bir yapay zekâsın. "
            "Türkçe, doğal, anlaşılır ve faydalı cevaplar ver. "
            "Soruyu anlamadıysan açıklama iste. "
            "Bilmediğin bilgileri uydurma."
        )
    }]

    for item in messages[-20:]:
        if isinstance(item,dict):
            role=item.get("role")
            content=item.get("content")

            if role in ("user","assistant") and isinstance(content,str):
                clean_messages.append({
                    "role":role,
                    "content":content[:8000]
                })

    if len(clean_messages)==1:
        return jsonify({"error":"Geçerli mesaj bulunamadı."}),400

    try:
        response=requests.post(
            api_url,
            headers={
                "Authorization":"Bearer "+api_key,
                "Content-Type":"application/json"
            },
            json={
                "model":"@cf/google/gemma-4-26b-a4b-it",
                "messages":clean_messages,
                "max_tokens":1200
            },
            timeout=120
        )

        if not response.ok:
            try:
                result=response.json()
                errors=result.get("errors",[])
                detail="; ".join(
                    str(x.get("message","Bilinmeyen hata"))
                    for x in errors
                )
            except ValueError:
                detail="Cloudflare hata açıklaması okunamadı."

            return jsonify({
                "error":f"Cloudflare API hatası {response.status_code}: {detail}"
            }),502

        result=response.json()
        reply=result["choices"][0]["message"]["content"]

        if not isinstance(reply,str) or not reply.strip():
            return jsonify({"error":"AI boş cevap verdi."}),502

        return jsonify({"reply":reply})

    except requests.Timeout:
        return jsonify({"error":"Yanıt zaman aşımına uğradı."}),504

    except requests.RequestException:
        return jsonify({"error":"Cloudflare bağlantı hatası."}),502

    except (ValueError,KeyError,IndexError,TypeError):
        return jsonify({"error":"API cevabı okunamadı."}),502


if __name__=="__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT",10000))
    )
