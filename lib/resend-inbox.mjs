import {resendRequest} from './resend-mail.mjs';
const enc=new TextEncoder();
const decode=value=>Uint8Array.from(atob(value),c=>c.charCodeAt(0));
const reply=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'no-store'}});
const uuid=value=>typeof value==='string'&&/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(value);

export async function verifyResendWebhook(raw,headers,secret,now=Date.now()) {
 try {
  const id=headers.get('svix-id'),time=headers.get('svix-timestamp'),signatures=headers.get('svix-signature')||'';
  if(!id||!/^\d+$/.test(time||'')||Math.abs(now/1000-Number(time))>300||signatures.length>8192)return false;
  const key=await crypto.subtle.importKey('raw',decode(secret.replace(/^whsec_/,'')),{name:'HMAC',hash:'SHA-256'},false,['verify']);
  const bytes=enc.encode(`${id}.${time}.${raw}`);
  for(const signature of signatures.split(' ').slice(0,10)) {
   if(!signature.startsWith('v1,'))continue;
   if(await crypto.subtle.verify('HMAC',key,decode(signature.slice(3)),bytes))return true;
  }
 } catch {}
 return false;
}

export async function handleResendInbox(req,env) {
 if(req.method!=='POST')return reply({error:'Method not allowed.'},405);
 if(!env.RESEND_API_KEY||!env.RESEND_WEBHOOK_SECRET||!env.RESEND_INBOX_ID||!env.LEAD_EMAIL_TO||!env.DB)return reply({error:'Inbox forwarding is not configured.'},503);
 if(Number(req.headers.get('Content-Length')||0)>262144)return reply({error:'Request too large.'},413);
 const raw=await req.text();
 if(raw.length>262144)return reply({error:'Request too large.'},413);
 if(!await verifyResendWebhook(raw,req.headers,env.RESEND_WEBHOOK_SECRET))return reply({error:'Invalid webhook signature.'},401);
 let event;try{event=JSON.parse(raw);}catch{return reply({error:'Invalid request.'},400);}
 if(!event||typeof event!=='object'||Array.isArray(event))return reply({error:'Invalid request.'},400);
 const data=event.data;
 if(event.type!=='inbox.email.received'||data?.inbox_id!==env.RESEND_INBOX_ID)return reply({ok:true,ignored:true});
 if(data.email?.direction!=='inbound'||['spam','trash'].includes(data.thread?.folder))return reply({ok:true,ignored:true});
 if(!uuid(data.email_id)||!uuid(data.thread_id))return reply({error:'Invalid inbox event.'},400);
 const now=Date.now();
 try {
  const claimed=await env.DB.prepare('INSERT INTO inbox_forwards(email_id,thread_id,lease_until,attempts) VALUES (?,?,?,1) ON CONFLICT(email_id) DO UPDATE SET lease_until=excluded.lease_until,attempts=attempts+1 WHERE sent_at IS NULL AND lease_until<=? RETURNING email_id').bind(data.email_id,data.thread_id,now+600000,now).first();
  if(!claimed){
   const existing=await env.DB.prepare('SELECT sent_at FROM inbox_forwards WHERE email_id=?').bind(data.email_id).first();
   return existing?.sent_at?reply({ok:true,duplicate:true}):reply({error:'Forwarding in progress. Retry later.'},503);
  }
  // Provider forwarding preserves the original message and attachments. The
  // fixed recipient and inbox ID prevent this endpoint from becoming a relay.
  const result=await resendRequest(env,`/inboxes/${env.RESEND_INBOX_ID}/threads/${data.thread_id}/emails/${data.email_id}/forward`,'POST',{
   to:[env.LEAD_EMAIL_TO],
   text:'A new email arrived at info@elitesepticservice.net. The original message is included below. To reply from info@, open your inbox at https://resend.com/inboxes.'
  },{'Idempotency-Key':`elite-inbox-forward-${data.email_id}`});
  await env.DB.prepare('UPDATE inbox_forwards SET sent_at=?,provider_id=? WHERE email_id=?').bind(Date.now(),result.id,data.email_id).run();
  return reply({ok:true});
 } catch {
  await env.DB.prepare('UPDATE inbox_forwards SET lease_until=0 WHERE email_id=? AND sent_at IS NULL').bind(data.email_id).run().catch(()=>{});
  console.error('Inbox forwarding deferred');
  return reply({error:'Forwarding deferred. Retry later.'},503);
 }
}
