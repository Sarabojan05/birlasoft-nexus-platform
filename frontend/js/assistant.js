shell('assistant','AI Customer Assistant','<div class="grid grid-2"><div class="card"><div class="card-head"><div class="card-title">Customer context</div></div><div class="field"><label>Customer</label><select id="customer"><option value="CUST-001">Northstar Banking</option><option value="CUST-002">Harbor Health Network</option><option value="CUST-003">BrightMart Retail</option></select></div></div></div><div class="card chat" style="margin-top:16px"><div class="messages" id="messages"><div class="message bot">Hello. Ask about incidents, SLA risks, service health, or the latest update for the selected customer.</div></div><div class="chat-input"><input id="question" placeholder="What is the current service health?"/><button class="btn btn-primary" id="send">Send</button></div></div>');
async function send(){
const input=document.getElementById('question');
const question=input.value.trim();
if(!question)return;
const messages=document.getElementById('messages');
const user=document.createElement('div');
user.className='message user';
user.textContent=question;
messages.appendChild(user);
input.value='';
const loading=document.createElement('div');
loading.className='message bot';
loading.innerHTML='<span class="loader"></span>';
messages.appendChild(loading);
messages.scrollTop=messages.scrollHeight;
try{
const d=await api('/assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({customerId:document.getElementById('customer').value,role:'customer',question})});
loading.innerHTML=(d.source==='gemini'?'<span class="status status-good">GEMINI</span><br>':'<span class="status status-warning">DEMO FALLBACK</span><br>')+d.answer;
}catch(e){loading.innerHTML=`<span class="error">${e.message}</span>`}
messages.scrollTop=messages.scrollHeight;
}
document.getElementById('send').onclick=send;
document.getElementById('question').onkeydown=e=>{if(e.key==='Enter')send()};
