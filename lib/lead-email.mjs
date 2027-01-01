import logo from './email-logo.mjs';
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
 const button = (label, href, variant='dark') => {
  const palette=!href?['#f0f3f1','#93a199','#e3e9e5']:variant==='gold'?['#f4c542','#0f2b29','#f4c542']:variant==='light'?['#e6f3eb','#21583e','#d2e5d9']:['#0f2b29','#ffffff','#0f2b29'];
  const tag=href?'a':'span';
  return `<${tag}${href?` href="${escape(href)}"`:' aria-disabled="true"'} style="display:block;padding:13px 8px;border:1px solid ${palette[2]};border-radius:8px;background:${palette[0]};color:${palette[1]};text-align:center;font-size:13px;line-height:1.3;font-weight:bold;text-decoration:none">${label}</${tag}>`;
 };
 const fullMessage=String(lead.message || 'No additional message.');
 const shortened=fullMessage.length>320;
 const messagePreview=shortened?fullMessage.slice(0,320).trimEnd()+'…':fullMessage;
 const customerEmail = address(lead.email) ? lead.email : '';
 const reply=customerReply(lead);
 const subject = `[Elite Septic #${lead.id}] ${String(lead.name).slice(0,80)} — ${lead.service}`.replace(/[\r\n]+/g,' ');
 const text = `ELITE SEPTIC SERVICE\nNew lead received · Lead #${lead.id}\n\nName: ${lead.name}\nPhone: ${phone}\nEmail: ${customerEmail || 'Not provided'}\nService: ${lead.service}\nReceived: ${received} (East Texas)\n\nCustomer message:\n${lead.message || 'No additional message.'}\n\nCall: ${phone}\nDashboard: ${site}/leads/\n\nThis lead is saved in your dashboard. ${customerEmail?'Reply to this email to contact the customer directly.':'No customer email was provided. Please follow up by phone.'}`;
 const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>New estimate request</title></head><body style="margin:0;padding:0;background:#f1f6f3;font-family:Arial,Helvetica,sans-serif;-webkit-text-size-adjust:100%">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">${escape(lead.name)} · ${escape(lead.service)} · ${escape(phone)}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#f1f6f3"><tr><td align="center" style="padding:18px 10px">
<table role="presentation" width="560" cellspacing="0" cellpadding="0" bgcolor="#ffffff" style="width:100%;max-width:560px;border:1px solid #dfe9e3;border-radius:14px;overflow:hidden;background:#ffffff">
<tr><td bgcolor="#ffffff" style="padding:15px 20px;border-bottom:3px solid #f4c542"><table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td><img src="cid:elite-septic-logo" width="126" height="43" alt="Elite Septic Service" style="display:block;width:126px;height:43px;background:#ffffff;border:0"></td><td align="right" valign="middle"><span style="display:inline-block;padding:6px 9px;border-radius:6px;background:#e6f3eb;color:#21583e;font-size:10px;font-weight:bold;white-space:nowrap">LEAD #${escape(lead.id)}</span></td></tr></table></td></tr>
<tr><td style="padding:18px 20px 16px"><p style="margin:0 0 6px;font-size:10px;letter-spacing:1.3px;font-weight:bold;color:#71857c;text-transform:uppercase">New estimate request</p><h1 style="margin:0 0 4px;font-size:21px;line-height:1.3;color:#0f2b29;overflow-wrap:anywhere;word-break:break-word">${escape(lead.name)}</h1><p style="margin:0 0 12px;font-size:13px;line-height:1.5;color:#527267">${escape(lead.service)}</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0">${detail('Phone',`<a href="tel:${escape(tel)}" style="color:#0f2b29;text-decoration:none;font-weight:bold">${escape(phone)}</a>`)}${detail('Email',customerEmail?`<a href="mailto:${escape(encodeURIComponent(customerEmail))}" style="color:#0f2b29;text-decoration:none">${escape(customerEmail)}</a>`:'Not provided')}</table>
<div style="margin:13px 0 16px;padding:12px 14px;border-radius:8px;background:#f3f7f4;border-left:3px solid #f4c542"><div style="font-size:13px;line-height:1.6;color:#29453d;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word">${escape(messagePreview)}</div>${shortened?`<a href="${site}/leads/" style="display:inline-block;margin-top:5px;font-size:11px;color:#21583e">Full message in dashboard</a>`:''}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed"><tr><td width="50%" style="padding-right:4px">${button('Call Customer',tel?`tel:${tel}`:null,'gold')}</td><td width="50%" style="padding-left:4px">${button('Email Now',reply?.url,'light')}</td></tr><tr><td colspan="2" style="padding-top:8px">${button('View lead on Dashboard',`${site}/leads/`)}</td></tr></table>
<p style="margin:11px 0 0;font-size:10px;line-height:1.5;color:#71857c">${customerEmail?'Reply to this email to contact the customer directly.':'No customer email was provided. Please follow up by phone.'}</p></td></tr>
<tr><td style="padding:11px 20px;background:#f7faf7;border-top:1px solid #e4ebe7;font-size:10px;line-height:1.5;color:#71857c">${escape(received)} · East Texas<br><span style="color:#29453d">Elite Septic Service</span></td></tr>
</table></td></tr></table></body></html>`;
 return {to:recipient,from:{email:sender,name:'Elite Septic Service'},subject,html,text,attachments:[{filename:'elite-septic-logo.png',type:'image/png',disposition:'inline',contentId:'elite-septic-logo',content:logo}],headers:{'X-Entity-Ref-ID':`elite-lead-${lead.id}-${crypto.randomUUID()}`},...(customerEmail?{replyTo:customerEmail}:{})};
}

// Filtered submissions are kept, with the reason as the note, but get the "spam" status, which
// sendPendingLeadEmails skips. Restoring one in the dashboard sends its email as usual.
export async function saveLead(env, values, spamNote = '') {
 const [insert] = await env.DB.batch([
  spamNote
   ? env.DB.prepare("INSERT INTO leads(name,phone,email,service,message,status,note) VALUES (?,?,?,?,?,'spam',?) RETURNING *").bind(...values,spamNote)
   : env.DB.prepare('INSERT INTO leads(name,phone,email,service,message) VALUES (?,?,?,?,?) RETURNING *').bind(...values),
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
