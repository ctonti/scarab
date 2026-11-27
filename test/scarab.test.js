import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { Client } from '@modelcontextprotocol/client';
import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';
import { drawStimulus, parseCorpus, parseProbability } from '../engine.js';

const serverPath = fileURLToPath(new URL('../server.js', import.meta.url));
const corpus = JSON.parse(await readFile(new URL('../corpus/en.json', import.meta.url), 'utf8'));
const pools = parseCorpus(corpus);

test('both built-in corpora share the same concepts across 18 balanced families', async () => {
  const italian = JSON.parse(await readFile(new URL('../corpus/it.json', import.meta.url), 'utf8'));
  assert.equal(corpus.language, 'en');
  assert.equal(italian.language, 'it');
  parseCorpus(italian);
  assert.deepEqual(Object.keys(italian.pools), Object.keys(corpus.pools));
  assert.equal(Object.keys(corpus.pools).length, 18);
  for (const [name, entries] of Object.entries(corpus.pools)) {
    assert.equal(entries.length, 12, name);
    assert.deepEqual(italian.pools[name].map(({ id }) => id), entries.map(({ id }) => id), name);
  }
  for (const data of [corpus, italian]) {
    const labels = Object.values(data.pools).flat().map(({ representations }) => representations.minimal.toLowerCase());
    assert.equal(new Set(labels).size, 216);
  }
});

test('the engine draws exposure, family, concept and representation in order', () => {
  let calls = 0;
  assert.equal(drawStimulus(pools, 0.05, () => {
    calls++;
    return 0.05;
  }), null);
  assert.equal(calls, 1);

  const fixture = [pools[0].slice(0, 3), pools.at(-1).slice(0, 3)];
  const samples = [0.01, 0.99, 0.5, 0.99].values();
  const stimulus = drawStimulus(fixture, 0.05, () => samples.next().value);
  assert.equal(stimulus, fixture.at(-1)[1].representations.extended);
  assert.equal(samples.next().done, true);
});

test('validates probability and rejects empty families, duplicate IDs and missing text', () => {
  assert.equal(parseProbability(), 0.05);
  assert.equal(parseProbability('0'), 0);
  assert.equal(parseProbability('1'), 1);
  for (const value of ['', 'abc', '-0.1', '1.1']) {
    assert.throws(() => parseProbability(value), /SCARAB_PROBABILITY/);
  }

  const item = pools[0][0];
  const withPools = (modifiedPools) => ({ ...corpus, pools: modifiedPools });
  assert.throws(() => parseCorpus(withPools({})));
  assert.throws(() => parseCorpus(withPools({ vuoto: [] })));
  assert.throws(() => parseCorpus(withPools({ uno: [item], due: [item] })), /Duplicate corpus ID/);
  assert.throws(() => parseCorpus(withPools({
    uno: [{ ...item, representations: { minimal: 'M', synthetic: 'S' } }],
  })));
});

for (const probability of ['0', '1']) {
  test(`MCP stdio exposes one tool and returns the expected result with p=${probability}`, async (t) => {
    const transport = new StdioClientTransport({
      command: process.execPath,
      args: [serverPath],
      env: { SCARAB_PROBABILITY: probability },
    });
    const client = new Client({ name: 'scarab-test', version: '0.1.0' });
    t.after(() => client.close());
    await client.connect(transport);

    const { tools } = await client.listTools();
    assert.deepEqual(tools.map(({ name }) => name), ['scarab']);
    assert.match(tools[0].description, /^Draws a random semantic stimulus/);
    assert.equal(tools[0].inputSchema.additionalProperties, false);
    assert.deepEqual(tools[0].outputSchema.required, ['stimulus']);

    const result = await client.callTool({ name: 'scarab', arguments: {} });
    assert.equal(result.isError ?? false, false);
    assert.deepEqual(Object.keys(result.structuredContent), ['stimulus']);
    assert.deepEqual(JSON.parse(result.content[0].text), result.structuredContent);
    if (probability === '0') {
      assert.equal(result.structuredContent.stimulus, null);
    } else {
      assert.ok(pools.some((pool) => pool.some(({ representations }) =>
        Object.values(representations).includes(result.structuredContent.stimulus))));
    }

    const invalid = await client.callTool({ name: 'scarab', arguments: { prompt: 'extra' } });
    assert.equal(invalid.isError, true);
  });
}
