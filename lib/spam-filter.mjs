// Scores public form submissions. Most junk on this site is not bots but sales pitches
// (SEO, websites, video ads, directories) typed into the estimate form, so the score is
// based on what the message says as well as on fake details.
//
// Nothing is ever thrown away: a submission at or over SPAM_SCORE is saved with the "spam"
// status, sends no email, and can be restored from the dashboard's Spam filter. No single
// weak signal is enough by itself, so a real customer is not filtered for one odd detail.
export const SPAM_SCORE = 4;
const OWN_PHONE = '9362083153';

const digits = value => {
 const d = String(value ?? '').replace(/\D/g, '');
 return d.length === 11 && d[0] === '1' ? d.slice(1) : d;
};
// US numbers: area code and exchange start with 2-9, and the area code is never N11.
export const validPhone = value => {
 const d = digits(value);
 return /^[2-9]\d{2}[2-9]\d{6}$/.test(d) && !/^\d11/.test(d) && !/^(\d)\1{9}$/.test(d);
};

const LINK = /(?:https?:\/\/|www\.)\S+|\b[a-z0-9-]+\.(?:com|net|org|io|co|info|biz|agency|media|online|site|website|store|shop|xyz|app|ai|dev|eu|ru|uk|in|me|us|pro|tech|digital)\b(?!@)/gi;

// [points, reason, pattern] tested against the message.
const MESSAGE_RULES = [
 [4, 'opt-out wording', /\bunsubscribe\b|\bopt[- ]?out\b|\breply\s+(?:with\s+)?["“']?(?:stop|no|yes)\b|won['’]?t (?:contact|hear from)|not a service request/i],
 [4, 'booking link', /calendly|cal\.com\/|\bt\.me\//i],
 [2, 'chat app', /\btelegram\b|\bzoom call\b|\bwhats\s?app\b/i],
 [4, 'code in message', /<\/?a\b|<script|\[url[=\]]/i],
 [4, 'adult, betting or crypto', /\b(?:casino|betting|crypto|bitcoin|forex|viagra|cialis|porn|escorts?)\b/i],
 [3, 'SEO pitch', /\bseo\b|\bback\s?links?\b|\bguest post|\b(?:rank(?:ing|ings)?|top (?:3|three|10|ten)|first page|page one)\b[^.]{0,40}\b(?:google|search|maps)\b|\bgoogle (?:rank|results)|search results|showing up in/i],
 [3, 'website pitch', /\b(?:build|built|building|redesign|design|make|fix|create|refresh)(?:ing)?\b[^.]{0,50}\bweb\s?sites?\b|\bnew (?:modern )?web\s?site\b|\bweb (?:design|develop)|\blanding page/i],
 [3, 'social media or ad pitch', /\bsocial media\b|\b(?:video|facebook|google|instagram) ads?\b|\b(?:facebook|instagram|tiktok|youtube)\b[^.]{0,40}\b(?:posts?|page|videos?|followers|updated)\b|\bfollowers\b|\bdigital marketing\b|\bmarketing agency\b/i],
 [3, 'lead selling', /\b(?:more|new|qualified|exclusive|quality) (?:leads|customers|clients)\b|\blead gen|\bfill (?:them|your (?:schedule|calendar))\b|\bbook(?:ed)? more jobs\b/i],
 [3, 'business offer', /\bbusiness (?:loan|funding|credit)\b|\bworking capital\b|\bvirtual assistant\b|\bdirectory\b|\bcatalogue\b|\bdomain (?:name )?(?:is )?for sale\b|\bit is for sale\b|\bautomations?\b|\bpartner (?:with|up)\b|\bpartnership\b|\bcold (?:call|email)|\boutsourc/i],
 [2, 'sales wording', /\bnot a pitch\b|\bright person\b|\bworth (?:a|30|15|10) (?:\w+ )?(?:conversation|chat|minutes|call)\b|\bno commission\b|\bfree (?:of charge|audit|preview|mockup|sample)\b|\bat no cost\b|\bwithout obligation\b|\bguaranteed?\b|\b(?:your business|local business(?:es)?|(?:your|local) competit(?:ion|ors?))\b|\bpay anything\b|\bfree to watch\b/i],
 [2, 'outreach opener', /\bi (?:came across|noticed|took a (?:close )?look at|was (?:on|looking at)|visited) [^.]{0,40}(?:your|septic services?['’]?s?) (?:web\s?site|site|facebook|page|business|profile|listing)|\byou['’]?re (?:currently )?not\b|\byou came up\b|\bdear (?:team|sir|owner|business)|\bi (?:run|help|own) [^.]{0,30}(?:business|compan|\.com|agency|king|brand)/i],
 [1, 'addresses the company', /\belite septic(?: services?)?\b/i]
];
// Things only somebody with a septic problem writes. They lower the score.
const CUSTOMER = [
 /\b(?:my|our) (?:\w+ )?(?:septic|tank|system|house|home|yard|toilets?|drains?|property|sewer|line|drain\s?field|aerobic|land|client is)\b/i,
 /\bback(?:ing|ed|s)? up\b|\boverflow|\bsmell|\bclog|\bgurgl|\bsprinkler|\balarm\b|\bfloat\b|\bleak|\bstanding water\b|\bsewage\b|\bbedrooms?\b|\bacres?\b/i
];

export function spamCheck(input, { previousSpam = false } = {}) {
 const text = value => String(value ?? '').trim();
 const name = text(input.name), phone = text(input.phone), email = text(input.email).toLowerCase(), message = text(input.message);
 const reasons = [];
 let score = 0;
 const add = (points, reason) => { score += points; reasons.push(reason); };

 if (digits(phone) === OWN_PHONE) add(5, 'our own phone number');
 else if (!validPhone(phone)) add(3, 'invalid US phone number');
 if (/^(?:test|testing|test user|tester|john doe|jane doe|asdf\w*|qwerty|abc|xxx)$/i.test(name)) add(3, 'placeholder name');
 if (LINK.test(name) || /https?:/i.test(name)) add(4, 'link in name');
 LINK.lastIndex = 0;
 if (/@[^@]*(?:seo|marketing|media|agency|studio|digital|webdesign|ugc|leadgen|directory)/.test(email)) add(2, 'marketing email address');

 // A customer may mention our own site; that is not a link to somebody else's.
 const body = message.replace(/(?:https?:\/\/)?(?:www\.)?elitesepticservice\.net\S*/gi, '').replace(/\S+@\S+/g, match => `${match.split('@')[0]}@`);
 if (LINK.test(body)) add(3, 'link in message');
 LINK.lastIndex = 0;
 for (const [points, reason, pattern] of MESSAGE_RULES) if (pattern.test(body)) add(points, reason);
 if (/[\p{Script=Cyrillic}\p{Script=Han}\p{Script=Arabic}\p{Script=Hangul}\p{Script=Thai}]{3}/u.test(name + ' ' + body)) add(4, 'foreign-script text');

 // Milliseconds the page was open, sent by assets/site.js.
 const elapsed = Number(input.elapsed);
 if (input.elapsed !== undefined && Number.isFinite(elapsed) && elapsed < 2500) add(3, 'sent too fast');
 if (previousSpam) add(2, 'sender marked as spam before');
 if (score) for (const pattern of CUSTOMER) if (pattern.test(body)) score -= 2;
 score = Math.max(0, score);
 return { spam: score >= SPAM_SCORE, score, reasons };
}
