import { sendResendEmail } from './resend-mail.mjs';
const site = 'https://elitesepticservice.net';
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const address = value => /^[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+$/.test(value || '');

export function customerReply(lead) {
 const email=String(lead.email || '').trim();
 if (!address(email)) return null;
 const singleLine=value=>String(value || '').replace(/[\r\n]+/g,' ').trim();
 const firstName=singleLine(lead.name).split(/\s+/)[0].slice(0,60) || 'there';
 const service=singleLine(lead.service).slice(0,150);
 const request=service&&!/^not sure/i.test(service)?service:'septic service';
 const subject=`Your ${request} request — Elite Septic Service`;
 const body=[
  `Hi ${firstName},`,
  '',
  `Thank you for contacting Elite Septic Service about ${request.toLowerCase()}. We'd be happy to help and provide a free estimate.`,
  '',
  'Could you please confirm the service address and a convenient time for us to call you?',
  '',
  'You can also call or text us at (936) 208-3153.',
  '',
  'Best regards,',
  'Elite Septic Service',
  'Serving Lufkin, Jasper & East Texas',
  site
 ].join('\r\n');
 return {subject,body,url:`mailto:${encodeURIComponent(email)}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`};
}

export function leadEmail(lead, recipient, sender) {
 if (!address(recipient) || !address(sender)) throw new Error('Invalid notification configuration');
 const phone = String(lead.phone || ''), tel = phone.replace(/[^+\d]/g, '');
 const received = new Intl.DateTimeFormat('en-US', {timeZone:'America/Chicago',month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'}).format(new Date(lead.created_at));
 const detail = (label, value) => `<tr><td width="56" valign="top" style="padding:5px 10px 5px 0;font-size:12px;line-height:1.5;color:#71857c">${label}</td><td style="padding:5px 0;font-size:13px;line-height:1.5;color:#0f2b29;overflow-wrap:anywhere;word-break:break-word">${value}</td></tr>`;
 const action = (label, href) => href?`<a href="${escape(href)}" style="display:inline-block;padding:5px 0;color:#164c3e;font-size:13px;line-height:1.5;text-decoration:underline">${label}</a>`:`<span aria-disabled="true" style="display:inline-block;padding:5px 0;color:#919991;font-size:13px;line-height:1.5">${label}</span>`;
 const fullMessage=String(lead.message || 'No additional message.');
 const shortened=fullMessage.length>320;
 const messagePreview=shortened?fullMessage.slice(0,320).trimEnd()+'…':fullMessage;
 const customerEmail = address(lead.email) ? lead.email : '';
 const reply=customerReply(lead);
 const subject = `[Elite Septic #${lead.id}] ${String(lead.name).slice(0,80)} — ${lead.service}`.replace(/[\r\n]+/g,' ');
 const text = `ELITE SEPTIC SERVICE\nNew lead received · Lead #${lead.id}\n\nName: ${lead.name}\nPhone: ${phone}\nEmail: ${customerEmail || 'Not provided'}\nService: ${lead.service}\nReceived: ${received} (East Texas)\n\nCustomer message:\n${lead.message || 'No additional message.'}\n\nCall: ${phone}\nDashboard: ${site}/leads/\n\nThis lead is saved in your dashboard. ${customerEmail?'Reply to this email to contact the customer directly.':'No customer email was provided. Please follow up by phone.'}`;
 const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>New lead received</title></head><body style="margin:0;padding:20px;background:#ffffff;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.6;color:#263b32;-webkit-text-size-adjust:100%">
<table role="presentation" width="560" cellspacing="0" cellpadding="0" style="width:100%;max-width:560px;margin:0 auto"><tr><td>
<p style="margin:0 0 16px;font-size:11px;color:#6d786f">ELITE SEPTIC SERVICE · LEAD #${escape(lead.id)}</p>
<h1 style="margin:0 0 12px;font-size:18px;font-weight:600;color:#263b32">New lead received</h1>
<p style="margin:0 0 14px;overflow-wrap:anywhere;word-break:break-word"><strong>${escape(lead.name)}</strong><br>${escape(lead.service)}</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0">${detail('Phone',`<a href="tel:${escape(tel)}" style="color:#263b32;text-decoration:none">${escape(phone)}</a>`)}${detail('Email',customerEmail?`<a href="mailto:${escape(encodeURIComponent(customerEmail))}" style="color:#263b32;text-decoration:none">${escape(customerEmail)}</a>`:'Not provided')}</table>
<div style="margin:14px 0;padding:0 0 0 12px;border-left:2px solid #dfe5e1"><div style="font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word">${escape(messagePreview)}</div>${shortened?`<a href="${site}/leads/" style="font-size:12px;color:#164c3e">Full message in dashboard</a>`:''}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed"><tr><td width="50%">${action('Call Customer',tel?`tel:${tel}`:null)}</td><td width="50%">${action('Email Now',reply?.url)}</td></tr><tr><td colspan="2">${action('View lead on Dashboard',`${site}/leads/`)}</td></tr></table>
<p style="margin:12px 0;font-size:11px;color:#6d786f">${customerEmail?'Reply to this email to contact the customer directly.':'No customer email was provided. Please follow up by phone.'}</p>
<p style="margin:16px 0 0;padding-top:10px;border-top:1px solid #edf0ed;font-size:11px;color:#6d786f">Received ${escape(received)} · East Texas</p>
</td></tr></table></body></html>`;
 return {to:recipient,from:{email:sender,name:'Elite Septic Service'},subject,html,text,headers:{'X-Entity-Ref-ID':`elite-lead-${lead.id}-${crypto.randomUUID()}`},...(customerEmail?{replyTo:customerEmail}:{})};
}

export async function saveLead(env, values) {
 const [insert] = await env.DB.batch([
  env.DB.prepare('INSERT INTO leads(name,phone,email,service,message) VALUES (?,?,?,?,?) RETURNING *').bind(...values),
  env.DB.prepare('INSERT INTO lead_notifications(lead_id) VALUES (last_insert_rowid())')
 ]);
 return insert.results[0];
}

export async function sendPendingLeadEmails(env, leadId) {
 if ((!env.RESEND_API_KEY && !env.LEAD_EMAIL) || !env.LEAD_EMAIL_TO || !env.LEAD_EMAIL_FROM) return;
 const now=Date.now();
 const {results}=await env.DB.prepare(`SELECT l.* FROM lead_notifications n JOIN leads l ON l.id=n.lead_id WHERE n.sent_at IS NULL AND n.next_attempt<=? AND l.status!='spam'${leadId?' AND l.id=?':''} ORDER BY n.next_attempt,l.id LIMIT 10`).bind(...(leadId?[now,leadId]:[now])).all();
 for (const lead of results) {
  // A lease prevents the request handler and retry cron from sending together.
  const claim=await env.DB.prepare('UPDATE lead_notifications SET attempts=attempts+1,next_attempt=? WHERE lead_id=? AND sent_at IS NULL AND next_attempt<=? RETURNING attempts').bind(now+600000,lead.id,now).first();
  if (!claim) continue;
  try {
   const message=leadEmail(lead,env.LEAD_EMAIL_TO,env.LEAD_EMAIL_FROM);
   if(env.RESEND_API_KEY)await sendResendEmail(env,message,`elite-lead-${lead.id}`);
   else await env.LEAD_EMAIL.send(message);
   await env.DB.prepare("UPDATE lead_notifications SET sent_at=?,last_error='' WHERE lead_id=?").bind(Date.now(),lead.id).run();
  } catch (error) {
   // Store only a provider error code, never customer details or mail content.
   const code=String(error.code||'EMAIL_DELIVERY_FAILED').replace(/[^a-zA-Z0-9_]/g,'').slice(0,100);
   const delay=Math.min(21600000,300000*2**Math.min(claim.attempts-1,7));
   await env.DB.prepare('UPDATE lead_notifications SET next_attempt=?,last_error=? WHERE lead_id=?').bind(Date.now()+delay,code,lead.id).run();
   console.error('Lead notification delivery deferred',lead.id,code);
  }
 }
}

export function scheduleLeadEmail(env, ctx, leadId) {
 const delivery=sendPendingLeadEmails(env,leadId).catch(()=>console.error('Lead notification processing deferred'));
 if(ctx?.waitUntil) ctx.waitUntil(delivery);
 return delivery;
}
