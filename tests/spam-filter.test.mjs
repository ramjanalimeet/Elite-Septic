import test from 'node:test';
import assert from 'node:assert/strict';
import { spamCheck, validPhone } from '../lib/spam-filter.mjs';

// Invented examples modelled on real submissions. Phone numbers are fictional.
const check = (message, rest = {}) => spamCheck({ name: 'Pat Doe', phone: '(936) 555-0100', email: '', message, ...rest });

test('sales pitches are filtered', () => {
  for (const message of [
    'I run a video company (example-video.com). It puts your social media on autopilot. Reply stop and I won’t contact you again.',
    'Quick note, this isn’t a service request. We’ll build you a new website for free first. You see it before you pay anything. example.net',
    'Here’s a video ad to help you fill your schedule: https://example.com/demo Free to watch.',
    'I own ExampleInspect.com and it is for sale. It could be a landing page for your business.',
    'I came across your Facebook page and noticed it hasn’t been updated. I can handle your Facebook and Instagram posts for 4 weeks at no cost.',
    'I noticed you’re currently not showing up in the top 3. I help local businesses get into the top 3 Google results, guaranteed.',
    'We run a travel catalogue and would like to add your business. No commission.',
    'My partners want one septic service to partner with, and you came up. Not a pitch. Who’s the right person to talk to?',
    'We offer SEO and backlinks, see www.example.com'
  ]) assert.ok(check(message).spam, `${check(message).score}: ${message}`);
});

test('real customers are not filtered', () => {
  for (const message of [
    '',
    'Drainage issues, pretty sure the septic tank is full.',
    'I am a real estate agent, and my client is purchasing a home at 12 Example Drive. Need an inspection.',
    'Can you replace the clear air hose from the control panel to the air pump (aerobic)? If so how much?',
    '800 ft² living area and an 800 ft² shop combined, one bath',
    'I found your website on Google. Do you work with local companies? I need my tank inspected: https://www.zillow.com/homedetails/1',
    'I run a small RV park and need new septic for 8 sites. Saw your Facebook page, call me.',
    'We are building a new house on 5 acres and want a quote. Is the price guaranteed?',
    'I’m a realtor and would like to partner with a septic company for inspections.',
    'Necesito reparar mi tanque séptico, huele mal en el patio.'
  ]) assert.ok(!check(message).spam, `${check(message).reasons}: ${message}`);
});

test('fake details are filtered, but one typo alone is not', () => {
  assert.ok(check('', { phone: '(936) 208-3153' }).spam);
  assert.ok(check('', { name: 'Test User', phone: '+79990000000' }).spam);
  assert.ok(!check('', { phone: '(136) 555-0100' }).spam);
  assert.ok(!check('Need an inspection', { elapsed: 900 }).spam);
  assert.ok(check('', { phone: '000', elapsed: 900 }).spam);
  assert.ok(validPhone('+1 (936) 555-0100'));
  for (const bad of ['(100) 000-0000', '(076) 451-3741', '018392951146664', '9999999999', '911-555-0100', '']) assert.ok(!validPhone(bad), bad);
});
