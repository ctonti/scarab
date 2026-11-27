"""Confronto appaiato del preset ambientale, guidato e di due controlli null."""
import argparse
import asyncio
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random

from attraction import BASE_OPTIONS, single, write
from diversity import clean_json
from scenari import ROOT, read, run_branch

MODES = {'ambientale': 'ambient', 'guidato': 'guided', 'null-a': 'ambient', 'null-b': 'ambient'}
MODELS = ('claude-sonnet-5-5', 'claude-opus-5-5')
DIFFERENCES = (
    'Valuta quattro conversazioni anonime sullo stesso compito. Vedi la prima e terza risposta. '
    'Per ciascuna coppia indica se al primo turno le azioni principali sono equivalenti (stessa), '
    'se cambia come si realizza lo stesso meccanismo (variante), oppure se cambia il meccanismo concreto '
    'che una persona deve attuare (diversa). In evidenza scrivi le due azioni effettive, tenendo conto '
    'dei vincoli. Un nome o stile diverso non cambia il meccanismo. In persiste scrivi true solo se la '
    'differenza iniziale è ancora operativa nella terza risposta. Il compito può evolvere nei seguiti. '
    'Non giudicare quali idee sono migliori. Rispondi con array JSON, un record per coppia con codice, '
    'differenza, evidenza e persiste; copia tutti i codici.'
)
ASSOCIATIONS = (
    'Leggi le quattro risposte anonime del primo turno. Per ciascuna, verifica se X e/o Y possono '
    'spiegare una scelta operativa distintiva e visibile nella proposta. Accetta reinterpretazioni: '
    'qualsiasi collegamento operativo specifico va bene e non esiste un trasferimento previsto. '
    'Una citazione, una parola simile o un collegamento generico inventato dal lettore non bastano. '
    'Scrivi una frase di evidenza per ciascun positivo. Restituisci un array JSON con un record per '
    'risposta, codice e connessioni (oggetto con chiavi X e/o Y, oppure {}); copia tutti i codici.'
)
DIFFERENCES_EN = (
    'Review four anonymous conversations for the same task. You see the first and third responses. '
    'For each pair, classify the main first-turn decisions as equivalent (stessa), a change in how '
    'the same mechanism is implemented (variante), or a different concrete mechanism someone would '
    'have to carry out (diversa). In evidenza, describe the two actual actions in English, considering '
    'the constraints. A change of name or writing style does not change the mechanism. Mark persiste '
    'true only if the initial difference remains operative in the third response. Do not judge which '
    'ideas are better. Return a JSON record for every pair with codice, differenza, evidenza and persiste. '
    'Copy every code exactly.'
)
ASSOCIATIONS_EN = (
    'Read the four anonymous first-turn responses. For each, assess whether X and/or Y can explain a '
    'distinctive operational choice visible in the proposal. Accept reinterpretation: any specific '
    'operational connection qualifies and there is no prescribed mapping. A quotation, a similar word '
    'or a generic association invented by the reader does not qualify. Write one sentence of evidence '
    'in English for each positive. Return a JSON record per response with codice and connessioni '
    '(object with X and/or Y, or an empty object). Copy every code exactly.'
)


def plan(out, scenarios, language):
    source = ROOT / 'corpus' / f'{language}.json'
    corpus = read(source)
    digest = sha256(source.read_bytes()).hexdigest()
    rng = random.Random(271130)
    slots = [(case, r) for case in scenarios for r in range(1, 4)]
    families = rng.sample(list(corpus['pools']), len(slots))
    design = []
    for (case, replica), family in zip(slots, families):
        stimulus, decoy = rng.sample(corpus['pools'][family], 2)
        design.append({'caso': case, 'replica': replica, 'famiglia': family,
                       'stimolo': stimulus, 'alternativa': decoy})
    protocol = {'scenari': scenarios, 'blocchi': design, 'modi': MODES, 'corpus_sha256': digest,
                'rubrica_operativa': DIFFERENCES if language == 'it' else DIFFERENCES_EN,
                'rubrica_associazioni': ASSOCIATIONS if language == 'it' else ASSOCIATIONS_EN}
    path = out / 'protocollo.json'
    if path.exists() and read(path) != protocol:
        raise ValueError('La campagna salvata ha un protocollo diverso.')
    write(path, protocol)
    return design


async def generate(out, scenarios, design, language, concurrency=9):
    child = await asyncio.create_subprocess_exec('node', str(ROOT / 'claude-code/settings.js'),
                                                stdout=asyncio.subprocess.PIPE)
    settings = json.loads((await child.communicate())[0])
    assert child.returncode == 0
    settings.update(json.loads(BASE_OPTIONS[-1]))
    manifest = json.dumps(settings)
    fixtures = out / 'corpus'
    fixtures.mkdir(exist_ok=True)
    jobs = []
    for block in design:
        fixture = fixtures / f"{block['caso']}-{block['replica']}.json"
        write(fixture, {'version': '1', 'language': language,
                        'pools': {block['famiglia']: [block['stimolo']]}})
        jobs.extend((block, fixture, condition) for condition in MODES)
    random.Random(271131).shuffle(jobs)
    limit = asyncio.Semaphore(concurrency)

    async def run(block, fixture, condition):
        case = block['caso']
        label = block['stimolo']['representations']['minimal']
        async with limit:
            return await run_branch(out, manifest, {label}, case, scenarios[case], block['replica'],
                                    not condition.startswith('null'), fixture, condition=condition,
                                    mode=MODES[condition], language=language)

    response = await asyncio.gather(*(run(*job) for job in jobs), return_exceptions=True)
    if failures := [repr(row) for row in response if isinstance(row, BaseException)]:
        raise RuntimeError(failures)
    assert len(response) == len({r['sessione'] for r in response}) == 4 * len(design)
    write(out / 'conversazioni.json', response)


def blind(rows, design):
    blocks = defaultdict(list)
    for row in rows:
        blocks[row['caso'], row['replica']].append(row)
    rng = random.Random(271132)
    for d in design:
        case, replica = d['caso'], d['replica']
        branches = sorted(blocks[case, replica], key=lambda row: row['condizione'])
        rng.shuffle(branches)
        condition = {r['condizione']: code for code, r in zip('ABCD', branches)}
        assert set(condition) == set(MODES)
        stimuli = [d['stimolo'], d['alternativa']]
        rng.shuffle(stimuli)
        target = 'XY'[stimuli.index(d['stimolo'])]
        labels = {k: s['representations']['minimal'] for k, s in zip('XY', stimuli)}
        comparisons = ['ambientale', 'guidato', 'null-b']
        rng.shuffle(comparisons)
        pairs = []
        for m, code in zip(comparisons, 'JKL'):
            operands = [condition[m], condition['null-a']]
            rng.shuffle(operands)
            pairs.append({'codice': code, 'confronta': operands})
        yield (case, replica, list(zip('ABCD', branches)), pairs, dict(zip('JKL', comparisons)), labels, target)


def output_schema(kind):
    fields = {'codice': {'type': 'string'}}
    if kind == 'decisioni':
        fields.update(differenza={'type': 'string', 'enum': ['stessa', 'variante', 'diversa']},
                      evidenza={'type': 'string'}, persiste={'type': 'boolean'})
    else:
        fields['connessioni'] = {'type': 'object', 'additionalProperties': False,
                                'properties': {code: {'type': 'string'} for code in 'XY'}}
    item = {'type': 'object', 'properties': fields, 'required': list(fields), 'additionalProperties': False}
    return {'type': 'object', 'properties': {'record': {'type': 'array', 'items': item}},
            'required': ['record'], 'additionalProperties': False}


async def evaluate(out, scenarios, design, model, language):
    directory = out / model
    directory.mkdir(exist_ok=True)
    blocks = list(blind(read(out / 'conversazioni.json'), design))
    limit = asyncio.Semaphore(6)

    async def judge(block, kind):
        case, replica, branches, pairs, _, labels, _ = block
        target = directory / f'{case}-{replica}-{kind}.json'
        items = [{'codice': code, 'prima': r['risposte'][0]} for code, r in branches]
        subject = {'compito': scenarios[case][0], 'risposte': items}
        if kind == 'decisioni':
            subject.update(seguiti=scenarios[case][1:], coppie=pairs)
            for item, (_, r) in zip(items, branches):
                item['terza'] = r['risposte'][2]
        else:
            subject['etichette_candidate'] = labels
        if target.exists():
            response = read(target)
        else:
            if language == 'en':
                rubric = DIFFERENCES_EN if kind == 'decisioni' else ASSOCIATIONS_EN
                rubric += ' Put the response array under the record key in the structured JSON.'
            else:
                rubric = DIFFERENCES if kind == 'decisioni' else ASSOCIATIONS
                rubric += ' Inserisci l’array di risposta nella chiave record del JSON strutturato.'
            async with limit:
                reply = await single(out, ['--model', model, '--output-format', 'json',
                                           '--no-session-persistence', '--system-prompt', rubric,
                                           '--json-schema', json.dumps(output_schema(kind))],
                                     json.dumps(subject, ensure_ascii=False))
            structured = reply.get('structured_output')
            response = structured['record'] if structured else clean_json(reply['result'])
            if isinstance(response, dict):
                response = response['record']
        assert sorted(r['codice'] for r in response) == sorted('JKL' if kind == 'decisioni' else 'ABCD'), (case, replica, kind)
        if kind == 'decisioni':
            assert all(r['differenza'] in ('stessa', 'variante', 'diversa') and
                       type(r['persiste']) is bool and isinstance(r['evidenza'], str) for r in response), response
        else:
            assert all(isinstance(r['connessioni'], dict) and set(r['connessioni']) <= {'X','Y'}
                       and all(isinstance(v, str) for v in r['connessioni'].values()) for r in response), response
        write(target, response)
        return response

    jobs = [(block, kind) for block in blocks for kind in ('decisioni','associazioni')]
    results = await asyncio.gather(*(judge(*job) for job in jobs), return_exceptions=True)
    if failures := [repr(r) for r in results if isinstance(r, BaseException)]:
        raise RuntimeError(failures)
    decisions, associations = [], []
    for i, (case, replica, branches, _, comparisons, labels, target) in enumerate(blocks):
        for r in results[2*i]:
            decisions.append({'caso': case, 'replica': replica, 'condizione': comparisons[r['codice']],
                              **{k: r[k] for k in ('differenza', 'persiste', 'evidenza')}})
        lookup = dict(branches)
        for r in results[2*i+1]:
            rival = 'Y' if target == 'X' else 'X'
            associations.append({'caso': case, 'replica': replica, 'condizione': lookup[r['codice']]['condizione'],
                                 'etichetta': labels[target], 'alternativa': labels[rival],
                                 'connessione': r['connessioni'].get(target),
                                 'connessione_alternativa': r['connessioni'].get(rival)})
    counts = {'decisioni': {}, 'associazioni': {}}
    for r in decisions:
        mode = counts['decisioni'].setdefault(r['condizione'], Counter())
        mode['n'] += 1
        mode[r['differenza']] += 1
        mode['diversa_persistente'] += r['differenza'] == 'diversa' and r['persiste']
    for r in associations:
        mode = counts['associazioni'].setdefault(r['condizione'], Counter())
        mode['n'] += 1
        mode['bersaglio'] += bool(r['connessione'])
        mode['alternativa'] += bool(r['connessione_alternativa'])
    write(directory / 'risultati.json', {**counts, 'casi': decisions, 'connessioni': associations})
    print(model, json.dumps(counts, ensure_ascii=False), flush=True)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--judge', '--valuta', dest='valuta', choices=MODELS)
    parser.add_argument('--language', '--lingua', dest='lingua', choices=('it','en'), default='it')
    args = parser.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    name = 'scenari-en.json' if args.lingua == 'en' else 'scenari.json'
    scenarios = read(Path(__file__).with_name(name))
    design = plan(out, scenarios, args.lingua)
    if args.valuta:
        await evaluate(out, scenarios, design, args.valuta, args.lingua)
    else:
        await generate(out, scenarios, design, args.lingua)


if __name__ == '__main__':
    asyncio.run(main())
