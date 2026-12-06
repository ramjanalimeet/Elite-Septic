const site = 'https://elitesepticservice.net';
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const address = value => /^[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+$/.test(value || '');

export function leadEmail(lead, recipient, sender) {
 if (!address(recipient) || !address(sender)) throw new Error('Invalid notification configuration');
 const phone = String(lead.phone || ''), tel = phone.replace(/[^+\d]/g, '');
 const received = new Intl.DateTimeFormat('en-US', {timeZone:'America/Chicago',month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'}).format(new Date(lead.created_at));
 const detail = (label, value) => `<tr><td style="padding:14px 0;border-bottom:1px solid #e4ebe7"><div style="font-size:11px;letter-spacing:1px;text-transform:uppercase;color:#71857c;margin-bottom:5px">${label}</div><div style="font-size:16px;line-height:1.6;color:#0f2b29;overflow-wrap:anywhere;word-break:break-word">${value}</div></td></tr>`;
 const button = (label, href, gold = false) => `<a href="${escape(href)}" style="display:inline-block;margin:0 8px 12px 0;padding:15px 22px;border-radius:10px;background:${gold?'#f4c542':'#0f2b29'};color:#${gold?'0f2b29':'ffffff'};font-size:14px;font-weight:bold;text-decoration:none">${label}</a>`;
 const customerEmail = address(lead.email) ? lead.email : '';
 const subject = `New lead #${lead.id}: ${String(lead.service).replace(/[\r\n]/g,' ')}`;
 const text = `ELITE SEPTIC SERVICE\nNew estimate request · Lead #${lead.id}\n\nName: ${lead.name}\nPhone: ${phone}\nEmail: ${customerEmail || 'Not provided'}\nService: ${lead.service}\nReceived: ${received} (East Texas)\n\nCustomer message:\n${lead.message || 'No additional message.'}\n\nCall: ${phone}\nDashboard: ${site}/leads/\n\nThis lead is saved in your dashboard. ${customerEmail?'Reply to this email to contact the customer directly.':'No customer email was provided. Please follow up by phone.'}`;
 const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>New estimate request</title></head><body style="margin:0;padding:0;background:#f1f6f3;font-family:Arial,Helvetica,sans-serif;-webkit-text-size-adjust:100%">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">${escape(lead.name)} requested ${escape(lead.service)}. Call ${escape(phone)} to follow up.</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f1f6f3"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="600" cellspacing="0" cellpadding="0" style="width:100%;max-width:600px;border:1px solid #dfe9e3;border-radius:18px;overflow:hidden;background:#ffffff">
<tr><td style="padding:26px 28px;background:#ffffff;border-bottom:1px solid #e4ebe7"><a href="${site}" style="text-decoration:none"><img src="${site}/wp-content/uploads/es-hero/logo-solid-640-1784744087.webp" width="150" alt="Elite Septic Service" style="display:block;width:150px;max-width:100%;height:auto;border:0"></a></td></tr>
<tr><td style="padding:30px 28px;background:#0f2b29;border-top:4px solid #f4c542"><div style="font-size:11px;letter-spacing:2px;color:#f4c542;font-weight:bold;text-transform:uppercase">A new opportunity</div><h1 style="margin:12px 0 10px;font-size:28px;line-height:1.2;color:#ffffff">Your next customer<br>is ready to talk.</h1><p style="margin:0;font-size:14px;line-height:1.7;color:#cbdcd4">A new estimate request just came in from your website.</p></td></tr>
<tr><td style="padding:26px 28px"><span style="display:inline-block;padding:7px 11px;border-radius:20px;background:#e6f3eb;color:#21583e;font-size:11px;font-weight:bold">NEW LEAD · #${escape(lead.id)}</span><h2 style="margin:16px 0 4px;font-size:23px;line-height:1.3;color:#0f2b29;overflow-wrap:anywhere;word-break:break-word">${escape(lead.name)}</h2><p style="margin:0 0 10px;font-size:14px;line-height:1.7;color:#6c8177">${escape(lead.service)}</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0">${detail('Phone',`<a href="tel:${escape(tel)}" style="color:#0f2b29;text-decoration:none;font-weight:bold">${escape(phone)}</a>`)}${detail('Email',customerEmail?`<a href="mailto:${escape(encodeURIComponent(customerEmail))}" style="color:#0f2b29;text-decoration:none">${escape(customerEmail)}</a>`:'Not provided')}${detail('Received · East Texas',escape(received))}</table>
<div style="margin:22px 0 24px;padding:18px;border-radius:12px;background:#f3f7f4;border-left:3px solid #f4c542"><div style="font-size:11px;letter-spacing:1px;color:#71857c;text-transform:uppercase;margin-bottom:8px">Customer message</div><div style="font-size:14px;line-height:1.8;color:#29453d;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word">${escape(lead.message || 'No additional message.')}</div></div>
${tel?button('Call customer',`tel:${tel}`,true):''}${button('Open leads dashboard',`${site}/leads/`)}
<p style="margin:2px 0 0;font-size:12px;line-height:1.7;color:#71857c">${customerEmail?'You can also reply to this email to contact the customer directly.':'No customer email was provided. Please follow up by phone.'}</p></td></tr>
<tr><td style="padding:20px 28px;background:#f7faf7;border-top:1px solid #e4ebe7;text-align:center"><p style="margin:0 0 5px;font-size:12px;font-weight:bold;color:#29453d">Elite Septic Service</p><p style="margin:0;font-size:11px;line-height:1.8;color:#71857c">Serving Lufkin, Jasper &amp; East Texas<br>This request is saved in your leads dashboard.</p></td></tr>
</table></td></tr></table></body></html>`;
 return {to:recipient,from:{email:sender,name:'Elite Septic Service'},subject,html,text,...(customerEmail?{replyTo:customerEmail}:{})};
}

export async function saveLead(env, values) {
 const [insert] = await env.DB.batch([
  env.DB.prepare('INSERT INTO leads(name,phone,email,service,message) VALUES (?,?,?,?,?) RETURNING *').bind(...values),
  env.DB.prepare('INSERT INTO lead_notifications(lead_id) VALUES (last_insert_rowid())')
 ]);
 return insert.results[0];
}

export async function sendPendingLeadEmails(env, leadId) {
 if (!env.LEAD_EMAIL || !env.LEAD_EMAIL_TO || !env.LEAD_EMAIL_FROM) return;
 const now=Date.now();
 const {results}=await env.DB.prepare(`SELECT l.* FROM lead_notifications n JOIN leads l ON l.id=n.lead_id WHERE n.sent_at IS NULL AND n.next_attempt<=? AND l.status!='spam'${leadId?' AND l.id=?':''} ORDER BY n.next_attempt,l.id LIMIT 10`).bind(...(leadId?[now,leadId]:[now])).all();
 for (const lead of results) {
  // A lease prevents the request handler and retry cron from sending together.
  const claim=await env.DB.prepare('UPDATE lead_notifications SET attempts=attempts+1,next_attempt=? WHERE lead_id=? AND sent_at IS NULL AND next_attempt<=? RETURNING attempts').bind(now+600000,lead.id,now).first();
  if (!claim) continue;
  try {
   await env.LEAD_EMAIL.send(leadEmail(lead,env.LEAD_EMAIL_TO,env.LEAD_EMAIL_FROM));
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
