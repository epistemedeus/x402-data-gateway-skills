import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
const root=new URL('../',import.meta.url);
test('all installed skill files retain discoverable names and descriptions',()=>{
 const names=fs.readdirSync(new URL('skills/',root));assert.equal(names.length,33);
 assert.ok(names.includes('public-page-markdown'));
 assert.ok(names.includes('samedaydesk-task-result'));
 assert.ok(names.includes('ein-llc-activation-continuation'));
 assert.ok(names.includes('lockfile-defect-report'));
 assert.ok(names.includes('neomorphic-lab-doctor'));
 assert.ok(names.includes('mcp-wire-check'));
 assert.ok(names.includes('a2a-card-lint'));
 assert.ok(names.includes('x402-wire-watch'));
 assert.ok(names.includes('agent-storefront-lint'));
 assert.ok(names.includes('acp-feed-lint'));
 assert.ok(names.includes('mcp-registry-lint'));
 assert.ok(names.includes('x402-cors-and-tags-check'));
 for(const name of names){const s=fs.readFileSync(new URL(`skills/${name}/SKILL.md`,root),'utf8');
  const front=s.match(/^---\n([\s\S]+?)\n---\n/);assert.ok(front,name);
  assert.match(front[1],new RegExp('(?:^|\\n)name: '+name+'(?:\\n|$)'));
  assert.match(front[1],/(?:^|\n)description: .+/);
  assert.ok(s.includes('# '),name);
 }
});
test('request guidance preserves HTTP POST and read JSON versus MCP distinctions',()=>{
 const web=fs.readFileSync(new URL('skills/web-extract/SKILL.md',root),'utf8');
 const body=JSON.parse(web.match(/`(\{"urls":.*?\})`/)[1]);assert.deepEqual(body,{urls:['https://example.com/'],fields:['title','text']});
 for(const phrase of ['provenance.capture','skipped_duplicate','status:null','JSON record','sourceOk','charset','not a comment pager'])assert.ok(web.includes(phrase),phrase);
 const catalog=fs.readFileSync(new URL('skills/samedaydesk-machine-commerce/SKILL.md',root),'utf8');assert.match(catalog,/End every\nrun before payment/);assert.match(catalog,/exact POST body/);
 const readme=fs.readFileSync(new URL('README.md',root),'utf8');assert.match(readme,/not a native Grok\/Heavy model/);assert.match(readme,/POST for `\/extract\/batch`/);
});
test('public installation docs defer payment authority to the live challenge',()=>{
 const readme=fs.readFileSync(new URL('README.md',root),'utf8');
 const entry=readme.split('## Install')[0];
 assert.match(entry,/https:\/\/agents\.samedaydesk\.com\/api\/actions/);
 assert.match(entry,/live challenge is the authority/);
 assert.doesNotMatch(entry,/accepts x402|native MPP|at last check/i);
 for(const name of ['company-enrich','wallet-enrich','wallet-policy-safety']){
  const skill=fs.readFileSync(new URL(`skills/${name}/SKILL.md`,root),'utf8');
  assert.match(skill,/offer actually\s+present in the live challenge/,name);
 }
});
