import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir,access} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const skip=new Set(['source','dist','node_modules','.git','.wrangler','scripts','tests','lib','wp-content']);
async function pages(dir=root){
 const result=[];
 for(const item of await readdir(dir,{withFileTypes:true})){
  if(skip.has(item.name))continue;
  const file=path.join(dir,item.name);
  if(item.isDirectory())result.push(...await pages(file));
  else if(item.name.endsWith('.html'))result.push({file,html:await readFile(file,'utf8')});
 }
 return result;
}
const published=await pages();

test('published copy, metadata and form labels do not advertise tank pumping',()=>{
 assert.ok(published.length>90);
 for(const {file,html} of published){
  assert.doesNotMatch(html,/\bpumping\b|\bpump[\s\-–—]*outs?\b|\bdesludg\w*\b|\bseptage\b|\btank\s+(?:cleaning|cleaned out|emptying)\b/i,path.relative(root,file));
 }
});

test('retired pumping guide is unpublished and has no remaining public links',async()=>{
 await assert.rejects(access(path.join(root,'blog/how-often-pump-septic-tank-east-texas/index.html')));
 for(const {file,html} of published)assert.ok(!html.includes('how-often-pump-septic-tank-east-texas'),path.relative(root,file));
 const redirects=await readFile(path.join(root,'_redirects'),'utf8');
 assert.match(redirects,/how-often-pump-septic-tank-east-texas\/\s+\/services\/septic-system-maintenance\/\s+301/);
});

test('generated structured data remains valid and supported maintenance/repair services stay available',()=>{
 for(const {file,html} of published){
  for(const match of html.matchAll(/<script\b[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/g))assert.doesNotThrow(()=>JSON.parse(match[1]),path.relative(root,file));
 }
 const home=published.find(p=>p.file===path.join(root,'index.html')).html;
 assert.match(home,/value="Septic System Maintenance"/);
 assert.match(home,/value="Septic Tank Repair"/);
 assert.match(home,/value="Septic Tank Inspection"/);
});
