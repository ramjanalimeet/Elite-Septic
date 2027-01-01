import { handleResendInbox } from './lib/resend-inbox.mjs';
import { saveLead, scheduleLeadEmail, sendPendingLeadEmails } from './lib/lead-email.mjs';
import { spamCheck } from './lib/spam-filter.mjs';
const enc = new TextEncoder();
const json = (data, status = 200, headers = {}) => new Response(JSON.stringify(data), {
 status, headers: {'Content-Type':'application/json', 'Cache-Control':'no-store', 'X-Content-Type-Options':'nosniff', ...headers}
});
const hash = async value => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(value))), b => b.toString(16).padStart(2,'0')).join('');
const clean = (v, max=200) => String(v ?? '').trim().slice(0,max);
const statuses = ['new','called','scheduled','done','spam'];
async function limit(env,key,max,seconds) {
 const now=Math.floor(Date.now()/1000);
 const row=await env.DB.prepare('INSERT INTO rate_limits(key,count,expires) VALUES (?,1,?) ON CONFLICT(key) DO UPDATE SET count=CASE WHEN expires < ? THEN 1 ELSE count+1 END, expires=CASE WHEN expires < ? THEN excluded.expires ELSE expires END RETURNING count').bind(key,now+seconds,now,now).first();
 return row.count<=max;
}
async function authenticated(req,env) {
 const cookie=req.headers.get('Cookie')||'';
 const token=cookie.match(/(?:^|;\s*)elite_session=([a-f0-9]{64})(?:;|$)/)?.[1];
 if(!token)return false;
 return !!await env.DB.prepare('SELECT token FROM sessions WHERE token=? AND expires>?').bind(await hash(token),Date.now()).first();
}
async function body(req) {
 if(Number(req.headers.get('Content-Length')||0)>16000)throw new Error('Request too large');
 const raw=await req.text();if(raw.length>16000)throw new Error('Request too large');
 return JSON.parse(raw);
}
// Native form posts (JavaScript blocked, slow or failed) send urlencoded or multipart bodies.
const isFormPost=req=>/^(application\/x-www-form-urlencoded|multipart\/form-data)/i.test(req.headers.get('Content-Type')||'');
async function formBody(req) {
 if(Number(req.headers.get('Content-Length')||0)>16000)throw new Error('Request too large');
 return Object.fromEntries([...(await req.formData()).entries()].filter(([,v])=>typeof v==='string'));
}
const page=(title,message,status)=>new Response(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${title} | Elite Septic Service</title><link rel="stylesheet" href="/assets/site.css"></head><body><main class="section"><div class="wrap wrap--narrow prose"><h1>${title}</h1><p>${message}</p><p><a class="btn btn--primary" href="tel:+19362083153">Call (936) 208-3153</a> <a class="btn btn--outline" href="/contact/">Back to the form</a></p></div></main></body></html>`,{status,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}});
function leadData(d) {
 const name=clean(d.name,120),phone=clean(d.phone,50),email=clean(d.email,200),service=clean(d.service,150)||'Not sure / something else',message=clean(d.message,4000);
 // Never lose a lead over the service dropdown: a blank choice means "not sure".
 if(!name||!phone)throw new Error('Name and phone are required.');
 if(email&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))throw new Error('Enter a valid email address.');
 return [name,phone,email,service,message];
}
const VISIT_TIMES = ['As soon as possible','This week','Next week','Just need a price'];
// Saves a public submission. Returns the lead id, or null when it was filed as spam.
async function receiveLead(env,ctx,d) {
 const values=leadData(d);
 const [,phone,email]=values;
 let previousSpam=false;
 try {
  const seen=await env.DB.prepare("SELECT COUNT(*) AS count FROM leads WHERE status='spam' AND (phone=? OR (email!='' AND lower(email)=lower(?)))").bind(phone,email).first();
  previousSpam=seen.count>0;
 } catch { /* the filter must never block a lead */ }
 const check=spamCheck(d,{previousSpam});
 // The visit time goes on top of the message, so it shows in the email and the dashboard.
 if(VISIT_TIMES.includes(d.when))values[4]=`Preferred visit: ${d.when}${values[4]?`\n\n${values[4]}`:''}`;
 const row=await saveLead(env,values,check.spam?`Auto-filtered: ${check.reasons.join(', ')}`:'');
 if(check.spam)return null;
 scheduleLeadEmail(env,ctx,row.id);
 return row.id;
}
// Safari only plays video from servers that answer byte-range requests.
async function serveVideo(req,env) {
 const res=await env.ASSETS.fetch(req);
 const range=req.headers.get('Range')?.match(/^bytes=(\d*)-(\d*)$/);
 const headers=new Headers(res.headers);headers.set('Accept-Ranges','bytes');
 if(res.status!==200||!range||(!range[1]&&!range[2])||req.method!=='GET')return new Response(res.body,{status:res.status,headers});
 const data=await res.arrayBuffer(),size=data.byteLength;
 const start=range[1]?Number(range[1]):Math.max(0,size-Number(range[2]));
 const end=range[1]&&range[2]?Math.min(Number(range[2]),size-1):size-1;
 headers.delete('Content-Length');
 if(start>end||start>=size){headers.set('Content-Range',`bytes */${size}`);return new Response(null,{status:416,headers});}
 headers.set('Content-Range',`bytes ${start}-${end}/${size}`);
 return new Response(data.slice(start,end+1),{status:206,headers});
}
export default {
 async scheduled(event,env,ctx) {
  ctx.waitUntil(sendPendingLeadEmails(env).catch(()=>console.error('Lead notification retry deferred')));
 },
 async fetch(req,env,ctx) {
 const url=new URL(req.url), path=url.pathname.replace(/\/$/,'');
 // One canonical host: www duplicates every page in search results.
 if(url.hostname.startsWith('www.')){url.hostname=url.hostname.slice(4);return Response.redirect(url.toString(),301);}
 // Old cached pages and no-JavaScript visitors post the quote form to /contact/.
 const formFallback=req.method==='POST'&&(path==='/contact'||path==='/api/submissions')&&isFormPost(req);
 if(path.endsWith('.mp4'))return serveVideo(req,env);
 if(!path.startsWith('/api/')&&!formFallback)return env.ASSETS.fetch(req);
 if(path==='/api/resend/inbox')return handleResendInbox(req,env);
 if(!env.DB)return json({error:'Lead storage is not configured.'},503);
 const mutation=!['GET','HEAD'].includes(req.method);
 if(mutation&&req.headers.get('Origin')!==url.origin)return json({error:'Invalid request origin.'},403);
 try {
 const ip=req.headers.get('CF-Connecting-IP')||'local';
 if(path==='/api/session'&&req.method==='GET')return json({authenticated:await authenticated(req,env)});
 if(path==='/api/login'&&req.method==='POST') {
  if(!env.DASHBOARD_PASSWORD)return json({error:'Dashboard password is not configured.'},503);
  if(!await limit(env,'login:'+ip,10,900))return json({error:'Too many attempts. Try again in 15 minutes.'},429);
  const d=await body(req);
  const a=await hash(JSON.stringify([clean(d.username,120),clean(d.password,500)])),b=await hash(JSON.stringify([env.DASHBOARD_USERNAME||'admin',env.DASHBOARD_PASSWORD]));
  let diff=a.length^b.length;for(let i=0;i<a.length;i++)diff|=a.charCodeAt(i)^b.charCodeAt(i);
  if(diff)return json({error:'Incorrect username or password.'},401);
  const token=Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,'0')).join('');
  const seconds=d.remember?2592000:43200;
  await env.DB.batch([env.DB.prepare('DELETE FROM sessions WHERE expires<?').bind(Date.now()),env.DB.prepare('INSERT INTO sessions(token,expires) VALUES (?,?)').bind(await hash(token),Date.now()+seconds*1000)]);
  return json({ok:true},200,{'Set-Cookie':`elite_session=${token}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=${seconds}`});
 }
 if(formFallback) {
  try {
   const d=await formBody(req);
   if(d.website)return Response.redirect(url.origin+'/thank-you/',303);
   if(!await limit(env,'submit:'+ip,8,3600))return page('Too many requests','Please call us instead — we answer 24/7.',429);
   await receiveLead(env,ctx,d);
   return Response.redirect(url.origin+'/thank-you/',303);
  } catch(e) {
   if(['Name and phone are required.','Enter a valid email address.','Request too large'].includes(e.message))return page('Please check the form',e.message,400);
   console.error('Lead form fallback failed');return page('We couldn’t send your request','Please try again, or call us.',500);
  }
 }
 if(path==='/api/submissions'&&req.method==='POST') {
  const d=await body(req);
  if(d.website)return json({ok:true});
  if(!await limit(env,'submit:'+ip,8,3600))return json({error:'Too many requests. Please call us instead.'},429);
  // No id means it was filtered: the sender sees the normal thank-you, and no conversion is counted.
  const id=await receiveLead(env,ctx,d);
  return json(id?{ok:true,id}:{ok:true},201);
 }
 if(!await authenticated(req,env))return json({error:'Please sign in.'},401);
 if(path==='/api/logout'&&req.method==='POST') {
  const token=(req.headers.get('Cookie')||'').match(/elite_session=([a-f0-9]{64})/)?.[1];
  if(token)await env.DB.prepare('DELETE FROM sessions WHERE token=?').bind(await hash(token)).run();
  return json({ok:true},200,{'Set-Cookie':'elite_session=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0'});
 }
 if(path==='/api/leads'&&req.method==='GET') {
  const {results}=await env.DB.prepare('SELECT * FROM leads ORDER BY created_at DESC, id DESC LIMIT 2000').all();
  return json({leads:results});
 }
 if(path==='/api/leads'&&req.method==='POST') {
  const d=await body(req),values=leadData(d);
  const row=await saveLead(env,values);
  scheduleLeadEmail(env,ctx,row.id);
  return json({lead:row},201);
 }
 const id=path.match(/^\/api\/leads\/(\d+)$/)?.[1];
 if(id&&req.method==='PATCH') {
  const d=await body(req);
  if(!statuses.includes(d.status))return json({error:'Invalid lead status.'},400);
  const row=await env.DB.prepare("UPDATE leads SET status=?, note=?, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? RETURNING *").bind(d.status,clean(d.note,4000),id).first();
  return row?json({lead:row}):json({error:'Lead not found.'},404);
 }
 return json({error:'Not found.'},404);
 } catch(e) {
 if(e instanceof SyntaxError)return json({error:'Invalid request.'},400);
 if(['Name and phone are required.','Enter a valid email address.','Request too large'].includes(e.message))return json({error:e.message},400);
 console.error('Lead API request failed');return json({error:'Unable to complete the request. Please try again.'},500);
 }
 }
};
