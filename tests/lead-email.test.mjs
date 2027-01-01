import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFile } from 'node:fs/promises';
import { leadEmail, customerReply, saveLead, sendPendingLeadEmails } from '../lib/lead-email.mjs';

const migrations = await Promise.all(['0001_leads.sql','0002_lead_notifications.sql'].map(name=>readFile(new URL(`../migrations/${name}`,import.meta.url),'utf8')));
const source=await readFile(new URL('../worker.js',import.meta.url),'utf8');
const {default:worker}=await import(`data:text/javascript;base64,${Buffer.from(source.replace("'./lib/spam-filter.mjs'",JSON.stringify(new URL('../lib/spam-filter.mjs',import.meta.url).href)).replace("'./lib/lead-email.mjs'",JSON.stringify(new URL('../lib/lead-email.mjs',import.meta.url).href)).replace("'./lib/resend-inbox.mjs'",JSON.stringify(new URL('../lib/resend-inbox.mjs',import.meta.url).href))).toString('base64')}`);
const values=['Taylor Example','(936) 555-0123','customer@example.test','Septic Tank Inspection','Please call after 3 pm.'];
function environment() {
 const db=new DatabaseSync(':memory:');migrations.forEach(sql=>db.exec(sql));
 const sent=[];
 return {
  db,sent,LEAD_EMAIL_TO:'owner@example.test',LEAD_EMAIL_FROM:'leads@elitesepticservice.net',
  LEAD_EMAIL:{async send(message){sent.push(message);return {messageId:'test-id'};}},
  DB:{
   prepare(sql){return {bind(...v){this.values=v;return this;},values:[],async first(){return db.prepare(sql).get(...this.values)||null;},async all(){return {results:db.prepare(sql).all(...this.values)};},async run(){return db.prepare(sql).run(...this.values);},async execute(){const s=db.prepare(sql);return s.columns().length?{results:s.all(...this.values)}:{results:[],meta:s.run(...this.values)};}};},
   async batch(statements){db.exec('BEGIN');try{const out=[];for(const s of statements)out.push(await s.execute());db.exec('COMMIT');return out;}catch(e){db.exec('ROLLBACK');throw e;}}
  }
 };
}

test('new leads and their notification jobs commit atomically; old leads are not queued',async()=>{
 const env=environment();
 env.db.exec("INSERT INTO leads(id,name,phone,service) VALUES (87,'Existing','9365550100','Repair')");
 const lead=await saveLead(env,values);
 assert.equal(lead.id,88);
 assert.deepEqual(env.db.prepare('SELECT lead_id FROM lead_notifications').all().map(r=>r.lead_id),[88]);
 env.db.exec('DROP TABLE lead_notifications');
 await assert.rejects(saveLead(env,values));
 assert.equal(env.db.prepare('SELECT COUNT(*) AS count FROM leads').get().count,2);
});

test('branded email escapes user content, includes contact actions and customer Reply-To',()=>{
 const lead={id:4,name:'Taylor <img src=x onerror=alert(1)>',phone:'9365550123',email:'customer@example.test',service:'Inspection & repair',message:'First line\n<script>alert(1)</script> বাংলা',created_at:'2026-12-06T15:00:00.000Z'};
 const message=leadEmail(lead,'owner@example.test','leads@elitesepticservice.net');
 assert.equal(message.to,'owner@example.test');assert.equal(message.replyTo,'customer@example.test');
 assert.match(message.html,/>Call Customer<|>Call Customer<\//);
 assert.match(message.html,/href="mailto:customer%40example.test\?subject=[^"]+&amp;body=[^"]+"[^>]*>Email Now<\/a>/);
 assert.match(message.html,/colspan="2"[^>]*>[\s\S]*>View lead on Dashboard<\/a>/);
 assert.match(message.html,/New estimate request/);assert.match(message.html,/#f4c542/);
 assert.match(message.html,/&lt;script&gt;/);assert.doesNotMatch(message.html,/<script>|onerror=alert\(1\)>/);
 assert.match(message.html,/tel:9365550123/);assert.match(message.html,/https:\/\/elitesepticservice.net\/leads\//);
 assert.match(message.text,/Dec 6, 2026, 9:00 AM CST/);assert.match(message.text,/বাংলা/);
 const withoutEmail=leadEmail({...lead,email:''},'owner@example.test','leads@elitesepticservice.net');
 assert.equal(withoutEmail.replyTo,undefined);assert.match(withoutEmail.html,/follow up by phone/);
 assert.match(withoutEmail.html,/<span aria-disabled="true"[^>]*>Email Now<\/span>/);
 assert.doesNotMatch(withoutEmail.html,/href="mailto:/);
});

test('notification sent once after success; concurrent processors share a lease',async()=>{
 const env=environment();const lead=await saveLead(env,values);
 await Promise.all([sendPendingLeadEmails(env,lead.id),sendPendingLeadEmails(env,lead.id)]);
 await sendPendingLeadEmails(env);
 assert.equal(env.sent.length,1);assert.equal(env.sent[0].to,'owner@example.test');
 assert.ok(env.db.prepare('SELECT sent_at FROM lead_notifications').get().sent_at);
});

test('delivery failure retains the lead and job, backs off, and retries successfully',async()=>{
 const env=environment();const lead=await saveLead(env,values);
 const send=env.LEAD_EMAIL.send;
 env.LEAD_EMAIL.send=async()=>{throw Object.assign(new Error('Do not store customer details'),{code:'E_DELIVERY_FAILED'});};
 await sendPendingLeadEmails(env,lead.id);
 let job=env.db.prepare('SELECT * FROM lead_notifications').get();
 assert.equal(job.sent_at,null);assert.equal(job.attempts,1);assert.equal(job.last_error,'E_DELIVERY_FAILED');
 assert.ok(job.next_attempt>Date.now()+250000);
 assert.equal(env.db.prepare('SELECT COUNT(*) AS count FROM leads').get().count,1);
 env.LEAD_EMAIL.send=send;await sendPendingLeadEmails(env);assert.equal(env.sent.length,0);
 env.db.exec('UPDATE lead_notifications SET next_attempt=0');
 await sendPendingLeadEmails(env);assert.equal(env.sent.length,1);
 job=env.db.prepare('SELECT * FROM lead_notifications').get();assert.ok(job.sent_at);assert.equal(job.last_error,'');
});

test('spam and unconfigured mail are not sent or claimed',async()=>{
 const env=environment();await saveLead(env,values);env.db.exec("UPDATE leads SET status='spam'");
 await sendPendingLeadEmails(env);assert.equal(env.sent.length,0);
 env.db.exec("UPDATE leads SET status='new'");env.LEAD_EMAIL=undefined;
 await sendPendingLeadEmails(env);assert.equal(env.db.prepare('SELECT attempts FROM lead_notifications').get().attempts,0);
});

test('public form remains successful when mail delivery fails; honeypot creates no lead or email',async()=>{
 const env=environment();const pending=[];
 env.LEAD_EMAIL.send=async()=>{throw new Error('Temporary failure');};
 const body=Object.fromEntries(['name','phone','email','service','message'].map((key,i)=>[key,values[i]]));
 const submit=data=>worker.fetch(new Request('https://elitesepticservice.net/api/submissions',{method:'POST',headers:{Origin:'https://elitesepticservice.net','Content-Type':'application/json'},body:JSON.stringify(data)}),env,{waitUntil:p=>pending.push(p)});
 const response=await submit(body);assert.equal(response.status,201);assert.equal((await response.json()).ok,true);
 await Promise.all(pending);
 assert.equal(env.db.prepare('SELECT COUNT(*) AS count FROM leads').get().count,1);
 assert.equal(env.db.prepare('SELECT sent_at FROM lead_notifications').get().sent_at,null);
 assert.equal((await submit({...body,website:'bot.example'})).status,200);
 assert.equal(env.db.prepare('SELECT COUNT(*) AS count FROM leads').get().count,1);
});

test('a filtered pitch is kept as spam with its reason, sends nothing, and emails once restored',async()=>{
 const env=environment();const pending=[];
 const res=await worker.fetch(new Request('https://elitesepticservice.net/api/submissions',{method:'POST',headers:{Origin:'https://elitesepticservice.net','Content-Type':'application/json'},body:JSON.stringify({name:'Alex Example',phone:'(936) 555-0100',message:'We can build you a new website and improve your SEO.'})}),env,{waitUntil:p=>pending.push(p)});
 await Promise.all(pending);
 assert.equal(res.status,201);assert.deepEqual(await res.json(),{ok:true});
 const row=env.db.prepare('SELECT status,note FROM leads').get();
 assert.equal(row.status,'spam');assert.match(row.note,/^Auto-filtered: .*website pitch/);
 await sendPendingLeadEmails(env);assert.equal(env.sent.length,0);
 env.db.exec("UPDATE leads SET status='new'");await sendPendingLeadEmails(env);assert.equal(env.sent.length,1);
});

test('compact email embeds the business logo as an inline opaque PNG',()=>{
 const message=leadEmail({id:3,name:'Taylor',phone:'9365550123',email:'',service:'Inspection',message:'Please call.',created_at:'2026-12-06T15:00:00Z'},'owner@example.test','info@elitesepticservice.net');
 const logo=message.attachments.find(a=>a.contentId==='elite-septic-logo');
 assert.equal(logo.type,'image/png');assert.equal(logo.disposition,'inline');
 const bytes=Buffer.from(logo.content,'base64');
 assert.equal(bytes.subarray(0,8).toString('hex'),'89504e470d0a1a0a');
 assert.equal(bytes[25],2);
 assert.match(message.html,/src="cid:elite-septic-logo"/);
 assert.doesNotMatch(message.html,/Your next customer/);
});

test('compact email previews long messages while retaining the full plain-text message',()=>{
 const longMessage='Please inspect the septic system. '.repeat(40);
 const message=leadEmail({id:3,name:'Taylor',phone:'9365550123',email:'',service:'Inspection',message:longMessage,created_at:'2026-12-06T15:00:00Z'},'owner@example.test','leads@elitesepticservice.net');
 assert.ok(message.text.includes(longMessage));
 assert.ok(!message.html.includes(longMessage));
 assert.match(message.html,/Full message in dashboard/);
});

test('separate leads receive distinct subjects and delivery references without reply-thread headers',()=>{
 const lead={id:29,name:'Taylor Example',phone:'9365550123',email:'customer@example.test',service:'Inspection',message:'Please call.',created_at:'2026-12-06T15:00:00Z'};
 const first=leadEmail(lead,'owner@example.test','leads@elitesepticservice.net');
 const second=leadEmail({...lead,id:30},'owner@example.test','leads@elitesepticservice.net');
 assert.notEqual(first.subject,second.subject);
 assert.match(first.subject,/Elite Septic #29/);assert.match(second.subject,/Elite Septic #30/);
 assert.notEqual(first.headers['X-Entity-Ref-ID'],second.headers['X-Entity-Ref-ID']);
 assert.notEqual(first.headers['X-Entity-Ref-ID'],leadEmail(lead,'owner@example.test','leads@elitesepticservice.net').headers['X-Entity-Ref-ID']);
 assert.equal(first.headers['In-Reply-To'],undefined);assert.equal(first.headers.References,undefined);
 assert.equal(first.replyTo,'customer@example.test');
 const unusual=leadEmail({...lead,name:'Taylor\r\nInjected: value',service:'Inspection\nRepair'},'owner@example.test','leads@elitesepticservice.net');
 assert.doesNotMatch(unusual.subject,/[\r\n]/);
});

test('Email Now prepares a personalized subject and body for the customer',()=>{
 const draft=customerReply({name:'John Smith',email:'john+request@example.test',service:'Septic Tank Inspection'});
 const url=new URL(draft.url);
 assert.equal(decodeURIComponent(url.pathname),'john+request@example.test');
 assert.match(url.searchParams.get('subject'),/Septic Tank Inspection/);
 assert.match(url.searchParams.get('body'),/^Hi John,/);
 assert.match(url.searchParams.get('body'),/service address/);
 assert.equal(customerReply({email:''}),null);
});
