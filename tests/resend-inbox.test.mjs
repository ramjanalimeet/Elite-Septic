import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFile} from 'node:fs/promises';
import {handleResendInbox,verifyResendWebhook} from '../lib/resend-inbox.mjs';
import {sendResendEmail} from '../lib/resend-mail.mjs';
import {leadEmail} from '../lib/lead-email.mjs';
const enc=new TextEncoder();
const migration=await readFile(new URL('../migrations/0003_inbox_forwards.sql',import.meta.url),'utf8');
const inbox='11111111-1111-4111-8111-111111111111';
const email='22222222-2222-4222-8222-222222222222';
const thread='33333333-3333-4333-8333-333333333333';
const event={type:'inbox.email.received',data:{inbox_id:inbox,email_id:email,thread_id:thread,email:{direction:'inbound'},thread:{folder:'inbox'}}};
function env(){
 const db=new DatabaseSync(':memory:');db.exec(migration);
 return {RESEND_API_KEY:'test-key',RESEND_WEBHOOK_SECRET:'whsec_'+btoa('a'.repeat(32)),RESEND_INBOX_ID:inbox,LEAD_EMAIL_TO:'owner@example.test',db,
 DB:{prepare(sql){return {values:[],bind(...values){this.values=values;return this;},async first(){return db.prepare(sql).get(...this.values)||null;},async run(){return db.prepare(sql).run(...this.values);}};}}};
}
async function signed(e,data=event,offset=0){
 const raw=JSON.stringify(data),id='msg_test',time=String(Math.floor(Date.now()/1000)+offset);
 const key=await crypto.subtle.importKey('raw',enc.encode('a'.repeat(32)),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const signature=await crypto.subtle.sign('HMAC',key,enc.encode(`${id}.${time}.${raw}`));
 return new Request('https://elitesepticservice.net/api/resend/inbox',{method:'POST',body:raw,headers:{'svix-id':id,'svix-timestamp':time,'svix-signature':'v1,'+btoa(String.fromCharCode(...new Uint8Array(signature)))}});
}

test('webhook accepts the raw signed body and rejects modified, expired or missing signatures',async()=>{
 const e=env(),req=await signed(e);
 const raw=await req.clone().text();
 assert.equal(await verifyResendWebhook(raw,req.headers,e.RESEND_WEBHOOK_SECRET),true);
 assert.equal(await verifyResendWebhook(raw+' ',req.headers,e.RESEND_WEBHOOK_SECRET),false);
 assert.equal((await handleResendInbox(await signed(e,event,-600),e)).status,401);
 assert.equal((await handleResendInbox(new Request(req.url,{method:'POST',body:raw}),e)).status,401);
});

test('only the configured inbox forwards to the fixed owner; duplicates and spam are skipped',async t=>{
 const e=env(),calls=[];
 t.mock.method(globalThis,'fetch',async(url,options)=>{calls.push({url,options});return Response.json({id:'forwarded-provider-id'});});
 assert.equal((await handleResendInbox(await signed(e),e)).status,200);
 assert.equal((await handleResendInbox(await signed(e),e)).status,200);
 assert.equal(calls.length,1);
 assert.equal(calls[0].url,`https://api.resend.com/inboxes/${inbox}/threads/${thread}/emails/${email}/forward`);
 assert.deepEqual(JSON.parse(calls[0].options.body).to,['owner@example.test']);
 assert.equal(calls[0].options.headers['Idempotency-Key'],`elite-inbox-forward-${email}`);
 assert.ok(e.db.prepare('SELECT sent_at FROM inbox_forwards').get().sent_at);
 assert.equal((await handleResendInbox(await signed(e,{...event,data:{...event.data,inbox_id:'other-inbox'}}),e)).status,200);
 assert.equal((await handleResendInbox(await signed(e,{...event,data:{...event.data,thread:{folder:'spam'}}}),e)).status,200);
 assert.equal((await handleResendInbox(await signed(e,{...event,type:'inbox.email.sent'}),e)).status,200);
 assert.equal(calls.length,1);
});

test('failed forwarding returns a retryable response and releases the processing lease',async t=>{
 const e=env();
 t.mock.method(globalThis,'fetch',async()=>Response.json({name:'rate_limit_exceeded'},{status:429}));
 assert.equal((await handleResendInbox(await signed(e),e)).status,503);
 const row=e.db.prepare('SELECT * FROM inbox_forwards').get();
 assert.equal(row.sent_at,null);assert.equal(row.lease_until,0);
});

test('malformed signed IDs do not reach provider URLs; missing configuration fails closed',async()=>{
 const e=env();
 assert.equal((await handleResendInbox(await signed(e,{...event,data:{...event.data,email_id:'../other'}}),e)).status,400);
 assert.equal((await handleResendInbox(await signed(e,null),e)).status,400);
 assert.equal((await handleResendInbox(await signed(e),{...e,RESEND_WEBHOOK_SECRET:''})).status,503);
});

test('Resend notifications use info sender, preserve Reply-To and keep retries idempotent',async()=>{
 const e=env(),calls=[];
 const lead={id:29,name:'John Smith',phone:'9365550123',email:'customer@example.test',service:'Septic Inspection',message:'Please call.',created_at:'2026-12-06T15:00:00Z'};
 const request=async(url,options)=>{calls.push({url,options});return Response.json({id:'sent-id'});};
 for(let i=0;i<2;i++)await sendResendEmail(e,leadEmail(lead,e.LEAD_EMAIL_TO,'info@elitesepticservice.net'),'elite-lead-29',request);
 const body=JSON.parse(calls[0].options.body);
 assert.equal(body.from,'Elite Septic Service <info@elitesepticservice.net>');
 assert.equal(body.attachments[0].content_type,'image/png');
 assert.equal(body.attachments[0].content_id,'elite-septic-logo');
 assert.equal(body.reply_to,'customer@example.test');assert.deepEqual(body.to,['owner@example.test']);
 assert.equal(calls[0].options.headers['Idempotency-Key'],'elite-lead-29');
 assert.equal(calls[0].options.body,calls[1].options.body);
 assert.match(body.html,/Email Now/);assert.match(body.html,/\?subject=/);
});
