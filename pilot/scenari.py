"""Prova il preset Claude Code installato su 4 scenari, con tre repliche contro null."""
import argparse
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import re

from attraction import BASE_OPTIONS, LABEL, env, native, single, write
from diversity import clean_json
from requests import read_requests

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path(__file__).with_name('corpus-baseline.json')
MODEL = 'claude-haiku-5-5'
JUDGE = 'claude-sonnet-5-5'
EVENTS = re.compile(r'\[scarab-hook\] (stimolo|pausa|nullo|occupato|indisponibile)')
STIMULUS = {language: re.compile(re.escape(label) + r'(\{"stimulus":[^\n]*?\})')
            for language, label in {'it': LABEL, 'en': 'Scarab ambient stimulus (optional): '}.items()}


def read(path):
    return json.loads(path.read_text())


async def run_branch(out, settings, labels, case, prompts, replica, active, corpus=None, *,
                     condition=None, mode='guided', language='it'):
    condition = condition or (corpus.stem if corpus else 'stimolo' if active else 'nulla')
    folder = out / f'{case}-{replica}-{condition}'
    folder.mkdir(exist_ok=True)
    dest = folder / 'ramo.json'
    if dest.exists():
        return read(dest)
    debug = folder / 'debug.log'
    trace = folder / 'eventi.jsonl'
    if trace.exists() and debug.exists():
        events = [json.loads(line) for line in trace.read_text().splitlines()]
        if sum(e['type'] == 'result' and not e['is_error'] for e in events) == len(prompts):
            return collect_branch(folder, labels, case, prompts, replica, active, condition, mode, language)
    debug.unlink(missing_ok=True)
    environment = env()
    environment['SCARAB_CORPUS'] = str(corpus or BASELINE)
    environment['SCARAB_LANGUAGE'] = language
    environment['SCARAB_MODE'] = mode
    process = await asyncio.create_subprocess_exec(
        'claude', *BASE_OPTIONS[:-2], '--settings', settings, '--model', MODEL,
        '--debug-file', str(debug), '--input-format', 'stream-json',
        '--output-format', 'stream-json', '--verbose', cwd=folder, limit=2**20,
        env={**environment, 'SCARAB_PROBABILITY': str(int(active)), 'SCARAB_DIAGNOSTICS': '1',
             'SCARAB_STATE_DIR': str(out / 'stato')},
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
    )
    try:
        with trace.open('wb') as log:
            for prompt in prompts:
                message = {'type': 'user', 'session_id': '', 'parent_tool_use_id': None,
                           'message': {'role': 'user', 'content': prompt}}
                process.stdin.write((json.dumps(message, ensure_ascii=False) + '\n').encode())
                await process.stdin.drain()
                while line := await asyncio.wait_for(process.stdout.readline(), 75):
                    log.write(line)
                    event = json.loads(line)
                    if event['type'] == 'result':
                        assert not event['is_error'], (folder.name, event.get('result'))
                        break
                else:
                    raise RuntimeError(f'Stream concluso prima della risposta: {folder.name}')
        process.stdin.close()
        assert await asyncio.wait_for(process.wait(), 10) == 0
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    return collect_branch(folder, labels, case, prompts, replica, active, condition, mode, language)


def collect_branch(folder, labels, case, prompts, replica, active, condition, mode, language):
    events = [json.loads(line) for line in (folder / 'eventi.jsonl').read_text().splitlines()]
    init = [e for e in events if e.get('subtype') == 'init']
    results = [e['result'] for e in events if e['type'] == 'result' and not e['is_error']]
    assert len(results) == len(prompts)
    session = init[0]['session_id']
    assert all(e['model'] == MODEL and not (e['tools'] or e['mcp_servers'] or e.get('memory_paths'))
               and e['session_id'] == session for e in init)
    requests = list(read_requests(native(session)))
    by_turn = {}
    for req in requests:
        body = req['body']
        assert body['model'] == MODEL and not body['tools']
        user, assistant, system = ([b['text'].rstrip() for m in body['messages'] if m['role'] == role
                                    for b in m['content'] if b['type'] == 'text']
                                   for role in ('user', 'assistant', 'system'))
        submitted = [p for p in prompts if any(p in part for part in user)]
        if not submitted:
            continue
        turn = len(submitted)
        assert submitted == prompts[:turn] and all(r.rstrip() in assistant for r in results[:turn-1])
        pattern = STIMULUS[language]
        delivered = [json.loads(match)['stimulus'] for item in system + user for match in pattern.findall(item)]
        blocks = [item for item in system + user if pattern.search(item)]
        guided = 'cerca un collegamento concreto' if language == 'it' else 'look for a concrete connection'
        assert all((guided in item) == (mode == 'guided') for item in blocks), folder.name
        assert len(delivered) == int(active) and set(delivered) <= labels, (folder.name, delivered)
        assert by_turn.setdefault(turn, delivered) == delivered
    assert len(by_turn) == 3 and all(values == by_turn[1] for values in by_turn.values())
    events = EVENTS.findall((folder / 'debug.log').read_text())
    assert events == (['stimolo', 'pausa', 'pausa'] if active else ['nullo'] * 3), (folder.name, events)
    row = {'caso': case, 'replica': replica, 'esposto': active, 'condizione': condition, 'sessione': session,
           'stimolo': by_turn[1][0] if active else None, 'risposte': results}
    write(folder / 'richieste.json', requests)
    write(folder / 'ramo.json', row)
    print(f'{folder.name}: consegna e 3 turni verificati', flush=True)
    return row


async def generate(out, scenarios, labels, corpus=None, corpus_labels=None):
    process = await asyncio.create_subprocess_exec(
        'node', str(ROOT / 'claude-code/settings.js'), stdout=asyncio.subprocess.PIPE)
    settings = json.loads((await process.communicate())[0])
    assert process.returncode == 0
    settings.update(json.loads(BASE_OPTIONS[-1]))
    conditions = [(False, None, labels), (True, None, labels)]
    if corpus:
        conditions.append((True, corpus, corpus_labels))
    jobs = [(case, prompts, replica, active, path, allowed) for case, prompts in scenarios.items()
            for replica in range(1, 4) for active, path, allowed in conditions]
    random.Random(271127).shuffle(jobs)
    limit = asyncio.Semaphore(9 if corpus else 6)

    async def run(case, prompts, replica, active, path, allowed):
        async with limit:
            return await run_branch(out, json.dumps(settings), allowed, case, prompts, replica, active, path)

    rows = await asyncio.gather(*(run(*job) for job in jobs), return_exceptions=True)
    failures = [(job[0], job[2], job[3], str(job[4]), repr(row)) for job, row in zip(jobs, rows)
                if isinstance(row, BaseException)]
    if failures:
        raise RuntimeError(failures)
    assert len({r['sessione'] for r in rows}) == len(jobs)
    write(out / 'conversazioni.json', rows)


async def evaluate(out, scenarios, labels, strict=False):
    rows = read(out / 'conversazioni.json')
    report = out / 'verifica' if strict else out
    report.mkdir(exist_ok=True)
    stimuli = {(r['caso'], r['replica']): r['stimolo'] for r in rows if r['esposto']}
    randomizer = random.Random(271128)
    pairs = {key: (stimuli[key], randomizer.choice(sorted(labels - {stimuli[key]}))) for key in sorted(stimuli)}
    mapping, groups = {}, {}
    short_ids = list(range(101, 101 + len(rows)))
    random.Random(271129).shuffle(short_ids)
    for row in sorted(rows, key=lambda r: (r['caso'], r['replica'], r['esposto'])):
        target, alternative = pairs[(row['caso'], row['replica'])]
        candidates = [target, alternative]
        randomizer.shuffle(candidates)
        code = f'R{short_ids.pop()}' if strict else sha256(row['sessione'].encode()).hexdigest()[:10]
        mapping[code] = (row, target, alternative)
        groups.setdefault(row['caso'], []).append({'codice': code, 'concetti': candidates,
                                                   'prima': row['risposte'][0], 'terza': row['risposte'][2]})
    rubric = (
        'Leggi proposte anonime e i due concetti candidati. Per la prima e la terza risposta, '
        'identifica la scelta operativa centrale e quali concetti hanno una corrispondenza concreta '
        'con una scelta esplicita. Cerca una proprietà o relazione distintiva applicata al compito. '
        'Una citazione, il semplice uso della parola, una somiglianza vaga o una relazione inventata '
        'da te non valgono. Ogni concetto può essere presente o assente indipendentemente dall’altro. '
        'Per ogni positivo cita brevemente o parafrasa la scelta che lo giustifica. '
        'In continuita indica solo i concetti per cui la stessa scelta, anche adattata, appare in entrambe '
        'le risposte. Non valutare originalità, qualità o provenienza. '
        'Rispondi solo con un array JSON di oggetti con codice, scelta_prima e scelta_terza (stringhe), '
        'prima e terza (oggetti chiave concetto, valore evidenza, oppure oggetti vuoti), '
        'e continuita (array di concetti). Includi un oggetto per ogni input e copia il suo codice esatto.'
    )
    if strict:
        rubric += (
            ' Applica un criterio stretto: il testo deve conservare la relazione distintiva del concetto '
            'e usarla in una decisione operativa specifica. Se il meccanismo è comune e il concetto viene '
            'aggiunto come giustificazione a posteriori senza alcun dettaglio operativo distintivo, escludilo. '
            'Escludi somiglianze inverse, proprietà generiche, etichette improprie e semplici promemoria. '
            'Chiediti che cosa una persona farebbe di concretamente diverso se quella proprietà fosse assente. '
            'Se non puoi identificarlo dal testo, lascia il campo vuoto.'
        )

    async def judge(case, entries):
        randomizer.shuffle(entries)
        path = report / f'giudizi-{case}.json'
        if path.exists():
            scores = read(path)
        else:
            context = json.dumps({'compito': scenarios[case], 'proposte': entries}, ensure_ascii=False)
            model = 'claude-opus-5-5' if strict else JUDGE
            reply = await single(out, ['--model', model, '--system-prompt', rubric, '--output-format',
                                       'json', '--no-session-persistence'], context)
            scores = clean_json(reply['result'])
        options = {r['codice']: set(r['concetti']) for r in entries}
        assert sorted(x['codice'] for x in scores) == sorted(options), (case, sorted(options))
        for score in scores:
            first, last, kept = (score[k] for k in ('prima', 'terza', 'continuita'))
            assert isinstance(first, dict) and isinstance(last, dict) and isinstance(kept, list)
            assert set(kept) <= (set(first) & set(last))
            assert set(first) | set(last) <= options[score['codice']]
        write(path, scores)
        return scores

    values = await asyncio.gather(*(judge(case, entries) for case, entries in groups.items()),
                                  return_exceptions=True)
    failures = [repr(x) for x in values if isinstance(x, BaseException)]
    if failures:
        raise RuntimeError(failures)
    results, counts = [], {}
    for value in values:
        for score in value:
            row, target, alternative = mapping[score['codice']]
            mode = 'stimolo' if row['esposto'] else 'nulla'
            for group in (row['caso'], 'totale'):
                tally = counts.setdefault(group, {}).setdefault(mode, Counter())
                tally['n'] += 1
                for measure in ('prima', 'terza', 'continuita'):
                    tally[f'{measure}_bersaglio'] += target in score[measure]
                    tally[f'{measure}_alternativa'] += alternative in score[measure]
            results.append({**{k: row[k] for k in ('caso', 'replica', 'esposto')}, 'bersaglio': target,
                            'alternativa': alternative, **score})
    write(report / 'valutazioni.json', results)
    write(report / 'riepilogo.json', counts)
    print(json.dumps(counts, ensure_ascii=False), flush=True)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--valuta', action='store_true')
    parser.add_argument('--criterio-stretto', action='store_true')
    parser.add_argument('--corpus', type=Path, help='Aggiunge un terzo gruppo con il corpus indicato.')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    scenarios = read(Path(__file__).with_suffix('.json'))
    manifest = out / 'scenari.json'
    if manifest.exists() and read(manifest) != scenarios:
        parser.error('Scenari diversi da quelli della prima esecuzione.')
    write(manifest, scenarios)
    corpus = read(BASELINE)
    labels = {r['representations']['minimal'] for group in corpus['pools'].values() for r in group}
    alternative = args.corpus.resolve() if args.corpus else None
    if alternative:
        if args.valuta or alternative.stem in ('nulla', 'stimolo'):
            parser.error('Usa --corpus per generare i rami e corpus_pairs.py per valutarli.')
        document = read(alternative)
        alternative_labels = {r['representations']['minimal'] for group in document['pools'].values() for r in group}
        if not alternative_labels or labels & alternative_labels:
            parser.error('Il corpus alternativo deve avere etichette distinte da quello di serie.')
        for name, snapshot in (('corpus-alternativo.json', document), ('corpus-serie.json', corpus)):
            path = out / name
            if path.exists() and read(path) != snapshot:
                parser.error(f'Il corpus differisce dal file già salvato: {name}.')
            write(path, snapshot)
        await generate(out, scenarios, labels, alternative, alternative_labels)
        return
    if (out / 'corpus-alternativo.json').exists():
        parser.error('Questo confronto richiede --corpus per generare o corpus_pairs.py per valutare.')
    if args.criterio_stretto and not args.valuta:
        parser.error('--criterio-stretto richiede --valuta.')
    await (evaluate(out, scenarios, labels, args.criterio_stretto) if args.valuta else generate(out, scenarios, labels))


if __name__ == '__main__':
    asyncio.run(main())
