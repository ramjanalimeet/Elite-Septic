export async function resendRequest(env,path,method='GET',body,headers={},request=fetch) {
 const response=await request(`https://api.resend.com${path}`,{
  method,headers:{Authorization:`Bearer ${env.RESEND_API_KEY}`,'Content-Type':'application/json',...headers},
  ...(body?{body:JSON.stringify(body)}:{}),signal:AbortSignal.timeout(15000)
 });
 const result=await response.json();
 if(!response.ok)throw Object.assign(new Error('Resend request failed'),{code:result.name||`RESEND_${response.status}`});
 return result;
}

export async function sendResendEmail(env,message,idempotencyKey,request=fetch) {
 const from=typeof message.from==='string'?message.from:`${message.from.name} <${message.from.email}>`;
 const payload={from,to:[message.to],subject:message.subject,html:message.html,text:message.text,
  headers:{...message.headers,'X-Entity-Ref-ID':idempotencyKey},...(message.replyTo?{reply_to:message.replyTo}:{}),
  ...(message.attachments?.length?{attachments:message.attachments.map(a=>({filename:a.filename,content:a.content,content_type:a.type,...(a.contentId?{content_id:a.contentId}:{})}))}:{})};
 return resendRequest(env,'/emails','POST',payload,{'Idempotency-Key':idempotencyKey},request);
}
