import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const hook = fileURLToPath(new URL('../claude-code/scarab-hook.js', import.meta.url));
const corpus = JSON.parse(await readFile(new URL('../corpus/it.json', import.meta.url), 'utf8'));
const labels = new Set(Object.values(corpus.pools).flat().map(({ representations }) => representations.minimal));
const english = JSON.parse(await readFile(new URL('../corpus/en.json', import.meta.url), 'utf8'));
const englishLabels = new Set(Object.values(english.pools).flat().map(({ representations }) => representations.minimal));
const alternativePath = fileURLToPath(new URL('../corpus/regole.json', import.meta.url));
const alternative = JSON.parse(await readFile(alternativePath, 'utf8'));
const alternativeLabels = new Set(Object.values(alternative.pools).flat().map(({ representations }) => representations.minimal));

test('the preset uses MCP labels, skips two turns, and keeps sessions isolated', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'scarab-test-'));
  t.after(() => rm(directory, { recursive: true, force: true }));

  function submit(session, probability, { corpusPath, language = 'it', mode = 'ambient' } = {}) {
    const environment = { ...process.env };
    delete environment.SCARAB_CORPUS;
    delete environment.SCARAB_LANGUAGE;
    if (corpusPath) environment.SCARAB_CORPUS = corpusPath;
    if (language) environment.SCARAB_LANGUAGE = language;
    const result = spawnSync(process.execPath, [hook], {
      encoding: 'utf8',
      timeout: 5000,
      input: JSON.stringify({ hook_event_name: 'UserPromptSubmit', session_id: session, prompt: 'Compito' }),
      env: { ...environment, SCARAB_STATE_DIR: directory, SCARAB_DIAGNOSTICS: '1',
        SCARAB_PROBABILITY: probability, SCARAB_REPRESENTATION: 'extended',
        SCARAB_MODE: mode },
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    return result;
  }

  function assertStimulus(result, { allowedLabels = labels, guided = false } = {}) {
    assert.match(result.stderr, /\[scarab-hook\] stimolo/);
    const { hookEventName, additionalContext } = JSON.parse(result.stdout).hookSpecificOutput;
    assert.equal(hookEventName, 'UserPromptSubmit');
    const [line, instruction] = additionalContext.split('\n');
    const { stimulus } = JSON.parse(line.slice(line.indexOf('{')));
    assert.ok(allowedLabels.has(stimulus));
    if (guided) {
      assert.match(instruction, /questa sola risposta.*cerca un collegamento concreto.*se lo ritieni pertinente/);
    } else {
      assert.equal(instruction, undefined);
    }
  }

  function assertSilent(result, diagnostic) {
    assert.equal(result.stdout, '');
    assert.ok(result.stderr.includes(`[scarab-hook] ${diagnostic}\n`), result.stderr);
  }

  assertStimulus(submit('aperta', '1'));
  assertSilent(submit('aperta', '1'), 'pausa');
  assertSilent(submit('controllo', '0'), 'nullo');
  assertSilent(submit('controllo', '0'), 'nullo');
  assertStimulus(submit('altra-sessione', '1'));
  assertSilent(submit('aperta', '1'), 'pausa');
  assertStimulus(submit('aperta', '1'));
  assertSilent(submit('errore', 'errata'), 'indisponibile');
  assertStimulus(submit('errore', '1'));
  assertStimulus(submit('corpus-regole', '1', { corpusPath: alternativePath }), { allowedLabels: alternativeLabels });
  assertStimulus(submit('guided', '1', { mode: 'guided' }), { guided: true });
  const englishTurn = submit('new-english-session', '1', { language: null });
  assertStimulus(englishTurn, { allowedLabels: englishLabels });
  assert.match(JSON.parse(englishTurn.stdout).hookSpecificOutput.additionalContext, /^Scarab ambient stimulus \(optional\):/);
});
