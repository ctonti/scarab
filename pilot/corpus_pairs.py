"""Valuta le decisioni dei tre rami appaiati senza mostrare le condizioni."""
import argparse
import asyncio
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

from attraction import single, write
from diversity import clean_json
from scenari import read

MODELS = ('claude-sonnet-5-5', 'claude-opus-5-5')
REVIEW = (
    'Valuta terne anonime di proposte per lo stesso compito. Per ogni proposta e per ciascuna delle due '
    'regole candidate, cerca una decisione operativa che realizzi la relazione distintiva indicata. '
    'Chiediti esattamente quale azione cambierebbe per chi deve attuare la proposta. '
    'Una citazione, un nome nuovo per una decisione comune, una somiglianza inversa, una metafora '
    'o una proprietà generica non bastano. Valuta la prima risposta e quella finale separatamente. '
    'Per un positivo inserisci la decisione concreta in una frase. Per la continuità, indica le regole '
    'per cui la stessa decisione, anche adattata, è operativa in entrambe le risposte. '
    'Applica gli stessi criteri alle tre proposte anche se sembrano simili. '
    'Non valutare qualità o originalità e non inferire quale regola sia stata mostrata. '
    'Restituisci solo un array JSON, un oggetto per terna con codice e proposte. '
    'Ogni proposta è un oggetto con codice, prima e ultima (oggetti con chiave X oppure Y e come '
    'valore la decisione o {} se nessuna), e continuita (array di X e/o Y, oppure []). '
    'Copia tutti i codici esatti. Includi anche le proposte senza corrispondenze.'
)


def concepts(*paths):
    return {item['representations']['minimal']: item['representations']['synthetic']
            for path in paths for pool in read(path)['pools'].values() for item in pool}


def prepare(rows, descriptions):
    paired = defaultdict(dict)
    for row in rows:
        paired[row['caso'], row['replica']][row['condizione']] = row
    groups = defaultdict(list)
    mapping = {}
    randomizer = random.Random(42711)
    for index, ((case, replica), pair) in enumerate(sorted(paired.items()), 1):
        control, = [r for r in pair.values() if not r['esposto']]
        original = pair['stimolo']
        alternative, = [r for key, r in pair.items() if key not in ('nulla', 'stimolo')]
        labels = [original['stimolo'], alternative['stimolo']]
        randomizer.shuffle(labels)
        keys = dict(zip(('X', 'Y'), labels))
        condition_order = [control, original, alternative]
        randomizer.shuffle(condition_order)
        triad = f'T{index:02d}'
        mapping[triad] = (keys, dict(zip(('A', 'B', 'C'), condition_order)))
        groups[case].append({
            'codice': triad,
            'regole': {k: {'nome': label, 'relazione': descriptions[label]} for k, label in keys.items()},
            'proposte': [{'codice': code, 'prima': r['risposte'][0], 'ultima': r['risposte'][2]}
                         for code, r in mapping[triad][1].items()],
        })
    assert len(mapping) == 12
    for group in groups.values():
        randomizer.shuffle(group)
    return groups, mapping


async def evaluate(out, scenarios, groups, model):
    directory = out / model
    directory.mkdir(exist_ok=True)

    async def judge(case, batch):
        destination = directory / f'{case}.json'
        if destination.exists():
            values = read(destination)
        else:
            text = json.dumps({'scenario': scenarios[case], 'terne': batch}, ensure_ascii=False)
            answer = await single(out, ['--model', model, '--output-format', 'json', '--system-prompt',
                                        REVIEW, '--no-session-persistence'], text)
            values = clean_json(answer['result'])
        assert sorted(x['codice'] for x in values) == sorted(entry['codice'] for entry in batch), case
        for triad in values:
            assert sorted(r['codice'] for r in triad['proposte']) == ['A', 'B', 'C'], (case, triad['codice'])
            for proposal in triad['proposte']:
                first, last, kept = (proposal[k] for k in ('prima', 'ultima', 'continuita'))
                assert isinstance(first, dict) and isinstance(last, dict) and isinstance(kept, list), proposal['codice']
                assert set(kept) <= (set(first) & set(last)) <= {'X', 'Y'}, proposal['codice']
                assert set(first) | set(last) <= {'X', 'Y'}, proposal['codice']
        write(destination, values)
        print(f'{model}, {case}: verificate {len(values)} terne', flush=True)
        return values

    result = await asyncio.gather(*(judge(case, batch) for case, batch in groups.items()), return_exceptions=True)
    if failures := [repr(r) for r in result if isinstance(r, BaseException)]:
        raise RuntimeError(failures)
    return [triad for batch in result for triad in batch]


def summarize(out, values, mapping, model):
    details, summary = [], {}
    for triad in values:
        labels, branches = mapping[triad['codice']]
        assessments = {branches[r['codice']]['condizione']: (branches[r['codice']], r)
                       for r in triad['proposte']}
        _, control = assessments['nulla']
        for condition, (row, judgment) in assessments.items():
            if condition == 'nulla':
                continue
            target, = [key for key, label in labels.items() if label == row['stimolo']]
            other = 'Y' if target == 'X' else 'X'
            first = target in judgment['prima']
            last = target in judgment['ultima']
            persists = target in judgment['continuita']
            control_first = target in control['prima']
            control_last = target in control['ultima']
            detail = {
                'caso': row['caso'], 'replica': row['replica'], 'condizione': condition,
                'stimolo': row['stimolo'], 'prima': judgment['prima'].get(target),
                'ultima': judgment['ultima'].get(target), 'persiste': persists,
                'nulla_prima': control['prima'].get(target), 'nulla_ultima': control['ultima'].get(target),
                'altra_regola_prima': judgment['prima'].get(other),
            }
            details.append(detail)
            for name in ('totale', row['caso']):
                tally = summary.setdefault(name, {}).setdefault(condition, Counter())
                tally['n'] += 1
                tally['bersaglio_T1'] += first
                tally['bersaglio_T3'] += last
                tally['bersaglio_nel_null_T1'] += control_first
                tally['bersaglio_nel_null_T3'] += control_last
                tally['altra_regola_T1'] += other in judgment['prima']
                tally['decisione_distinta_T1'] += first and not control_first
                tally['decisione_distinta_persistente'] += persists and not control_first and not control_last
    write(out / model / 'dettagli.json', details)
    write(out / model / 'riepilogo.json', summary)
    print(model, json.dumps(summary['totale'], ensure_ascii=False), flush=True)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--modello', choices=MODELS, default=MODELS[0])
    args = parser.parse_args()
    out = args.directory.resolve()
    descriptions = concepts(out / 'corpus-serie.json', out / 'corpus-alternativo.json')
    groups, mapping = prepare(read(out / 'conversazioni.json'), descriptions)
    write(out / 'criteri.json', {'rubrica': REVIEW, 'definizioni': descriptions})
    values = await evaluate(out, read(out / 'scenari.json'), groups, args.modello)
    summarize(out, values, mapping, args.modello)


if __name__ == '__main__':
    asyncio.run(main())
