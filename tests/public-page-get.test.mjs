import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {interpretSingle} from '../consumers/extract-record.mjs';

for (const name of ['samedaydesk-machine-commerce', 'web-extract']) {
  test(`${name} offers one daily GET before separate POST discovery`, () => {
    const guide = readFileSync(new URL(`../skills/${name}/SKILL.md`, import.meta.url), 'utf8');
    const [first, trial] = guide.split('## Check the separate POST trial');
    assert.match(first, /^description: .*GET \/try\/extract or GET \/try\/read/m);
    assert.match(first, /caller authorizes.*public HTTPS URL/);
    assert.match(first, /llms\.txt/);
    assert.match(first, /GET \/md\/<url>.*share one capped\s+allowance per client IP per UTC day/);
    assert.match(first, /Never switch between GET and POST as a fallback/);
    assert.match(first, /402\s+`free_trial_exhausted` with `charged:false` and no payment challenge\s+is an unsigned stop/);
    assert.match(first, /sourceOk:true.*status.*2xx.*error:null/);
    assert.match(first, /textTruncated.*\s+.*bodyTruncated.*truncated.*partial/);
    assert.match(trial, /expired trial stays closed even with a positive remaining count/);

    const expired = trial.split('\n').find(line => line.startsWith('| ') && line.includes('`expired`'));
    assert.match(expired, /\| Stop .*do not submit or automatically retry/);

    const target = 'https://example.org/search?q=a%26b&view=c+d#results';
    const query = new URLSearchParams({url: target}).toString();
    assert.ok(first.includes('new URLSearchParams({url: target}).toString()'));
    const choices = [...first.matchAll(/^- Choose `GET (\/try\/\w+)` \(`(\w+)`\)/gm)];
    assert.deepEqual(choices.map(m => m.slice(1)), [
      ['/try/extract', 'tryExtractPublicUrl'], ['/try/read', 'tryReadPublicUrl'],
    ]);
    for (const [, path] of choices) {
      const request = new URL(path + '?' + query, 'https://agents.samedaydesk.com');
      assert.deepEqual([...request.searchParams], [['url', target]]);
    }
  });
}

test('a delivered record still needs source, coverage and caller checks', () => {
  const url = 'https://example.com/';
  const record = {
    ok: true, sourceOk: true, status: 200, error: null, requestedUrl: url, finalUrl: url, url,
    title: 'Field notes', text: 'Rain at noon.',
    capture: {method: 'http-get-no-javascript', javascriptExecuted: false, bodyBytes: 80,
      maxBodyBytes: 3000000, charset: 'utf-8', charsetSource: 'content-type',
      textTruncated: false, bodyTruncated: false},
  };
  for (const change of [
    {status: 404, sourceOk: false}, {error: {code: 'source_error'}},
    {capture: undefined}, {sourceOk: undefined}, {text: ' '}, {finalUrl: null},
  ]) {
    assert.equal(interpretSingle({...record, ...change}).usableCandidate, false);
  }
  for (const flag of ['textTruncated', 'bodyTruncated']) {
    const result = interpretSingle({...record, capture: {...record.capture, [flag]: true}});
    assert.equal(result.usableCandidate, true);
    assert.equal(result.coverage, 'partial');
  }
  const read = {...record, text: undefined, markdown: '# Field notes', truncated: true};
  assert.equal(interpretSingle(read).coverage, 'partial');
  assert.equal(interpretSingle({...read, markdown: ''}).usableCandidate, false);
  const limit = interpretSingle({error: 'free_trial_exhausted', charged: false}, {merchantStatus: 402});
  assert.equal(limit.usableCandidate, false);
  assert.equal(limit.executionAuthorized, false);
  const next = 'https://example.org/search?q=a%26b&view=c+d#results';
  const result = interpretSingle({...record, requestedUrl: next, finalUrl: next, url: next});
  assert.equal(result.usableCandidate, true);
  assert.equal(result.coverage, 'bounded_no_completeness_proof');
});
