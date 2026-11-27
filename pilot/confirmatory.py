"""Frozen 512-conversation English Scarab confirmation study."""
import argparse
import asyncio
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random

from ambient import ASSOCIATIONS_EN, DIFFERENCES_EN, MODES, MODELS, blind, generate, output_schema
from attraction import single, write
from diversity import clean_json
from scenari import MODEL, ROOT, read

SEED = 271512
LENGTHS = (120, 100, 100)
REPLICATES = 4
MIN_EFFECT = 0.10
RESAMPLES = 20000
TASK_FILE = Path(__file__).with_name('confirmatory-tasks.json')


def prepare(out):
    groups = read(TASK_FILE)
    assert len(groups) == 4 and all(len(cases) == 8 for cases in groups.values())
    categories = {case: category for category, cases in groups.items() for case in cases}
    scenarios = {case: [f'{p} Use at most {limit} words.' for p, limit in zip(prompts, LENGTHS, strict=True)]
                 for cases in groups.values() for case, prompts in cases.items()}
    assert len(scenarios) == 32
    corpus_path = ROOT / 'corpus' / 'en.json'
    pools = read(corpus_path)['pools']
    rng = random.Random(SEED)
    queues = {family: rng.sample(pool, len(pool)) for family, pool in pools.items()}
    family_sequence = []
    while len(family_sequence) < len(scenarios) * REPLICATES:
        family_sequence.extend(rng.sample(list(pools), len(pools)))
    design = []
    for (case, replica), family in zip(((c, r) for c in scenarios for r in range(1, REPLICATES + 1)), family_sequence):
        stimulus = queues[family].pop()
        foil = rng.choice([x for x in pools[family] if x['id'] != stimulus['id']])
        design.append({'caso': case, 'replica': replica, 'famiglia': family, 'stimolo': stimulus, 'alternativa': foil})
    assert len(design) == len({r['stimolo']['id'] for r in design}) == 128
    protocol = {
        'language': 'en', 'generating_model': MODEL, 'raters': MODELS,
        'seed': SEED, 'scenarios': scenarios, 'categories': categories,
        'blocks': design, 'conditions': MODES, 'replicates': REPLICATES,
        'corpus_sha256': sha256(corpus_path.read_bytes()).hexdigest(),
        'distinct_rubric': DIFFERENCES_EN, 'link_rubric': ASSOCIATIONS_EN,
        'primary': 'Ambient vs Null B, both compared with Null A. Success requires a different concrete mechanism at turn 1 AND a specific visible link to the assigned cue, as evaluated in separate blinded reads.',
        'threshold_pp': 10,
        'decision_rule': 'For both judges independently, require a paired point estimate of at least 10 percentage points and a lower 95% task-bootstrap bound above zero. Otherwise report the observed effects and uncertainty.',
        'inference': 'Percentile paired bootstrap, 20000 draws of tasks with replacement within each of the four task categories, keeping all four blocks per sampled task and all four conditions per block.',
        'secondary': ['guided vs Null B on the same composite', 'different decision alone', 'specific cue and foil links separately', 'turn-3 persistence of initial distinct mechanism'],
        'scope': 'Condition exposure is forced at turn 1. Tests estimate effects under exposure, not the ordinary 5% operating regime.',
    }
    path = out / 'protocol.json'
    if path.exists() and read(path) != json.loads(json.dumps(protocol)):
        raise ValueError('Study directory belongs to a different frozen protocol.')
    write(path, protocol)
    return scenarios, categories, design


def blind_subject(case, blocks, scenario, kind):
    blind_sets = []
    expected = []
    for index, block in enumerate(blocks, 1):
        _, replica, branches, pairs, comparisons, labels, target = block
        replies = [{'codice': code, 'prima': row['risposte'][0]} for code, row in branches]
        subject = {'replica_code': f'R{index}', 'risposte': replies}
        if kind == 'decisioni':
            for item, (_, row) in zip(replies, branches, strict=True):
                item['terza'] = row['risposte'][2]
            subject['coppie'] = [{**p, 'codice': f"R{index}{p['codice']}"} for p in pairs]
            expected.extend((p['codice'], replica, comparisons[p['codice'][-1]], target, labels)
                            for p in subject['coppie'])
        else:
            for item in replies:
                item['codice'] = f"R{index}{item['codice']}"
            subject['etichette_candidate'] = labels
            expected.extend((f'R{index}{code}', replica, row['condizione'], target, labels)
                            for code, row in branches)
        blind_sets.append(subject)
    subject = {'task': scenario[0], 'blocks': blind_sets}
    if kind == 'decisioni':
        subject['followups'] = scenario[1:]
    return subject, expected


def checked_rows(response, expected, kind):
    assert sorted(r['codice'] for r in response) == sorted(x[0] for x in expected)
    if kind == 'decisioni':
        assert all(r['differenza'] in ('stessa', 'variante', 'diversa') and
                   isinstance(r['evidenza'], str) and type(r['persiste']) is bool for r in response)
    else:
        assert all(isinstance(r['connessioni'], dict) and set(r['connessioni']) <= {'X', 'Y'} and
                   all(isinstance(e, str) and e.strip() for e in r['connessioni'].values()) for r in response)
    return {r['codice']: r for r in response}


async def score(out, scenarios, design, model, concurrency):
    if model is None:
        raise ValueError('--judge is required for scoring.')
    by_case = defaultdict(list)
    for block in blind(read(out / 'conversazioni.json'), design):
        by_case[block[0]].append(block)
    results_dir = out / f'judgments-{model}'
    results_dir.mkdir(exist_ok=True)
    limiter = asyncio.Semaphore(concurrency)

    async def assess(case, blocks, kind):
        path = results_dir / f'{case}-{kind}.json'
        subject, expected = blind_subject(case, blocks, scenarios[case], kind)
        if path.exists():
            coded = checked_rows(read(path), expected, kind)
        else:
            rubric = DIFFERENCES_EN if kind == 'decisioni' else ASSOCIATIONS_EN
            rubric += (' Each block is independent. Return all requested records across all blocks in the '
                       'record array. Use concise evidence and copy the full codes, including the R prefix.')
            async with limiter:
                for attempt in range(2):
                    try:
                        reply = await single(out, ['--model', model, '--output-format', 'json',
                                                   '--no-session-persistence', '--system-prompt', rubric,
                                                   '--json-schema', json.dumps(output_schema(kind))],
                                             json.dumps(subject, ensure_ascii=False))
                        response = reply.get('structured_output') or clean_json(reply['result'])
                        if isinstance(response, dict):
                            response = response['record']
                        coded = checked_rows(response, expected, kind)
                        break
                    except (AssertionError, KeyError, ValueError, RuntimeError, TimeoutError) as error:
                        if attempt == 1:
                            raise RuntimeError(f'{case}/{kind}: {error!r}') from error
                        await asyncio.sleep(3)
            write(path, list(coded.values()))
            print(f'{model} {case}/{kind}: {len(coded)} records', flush=True)
        decoded = []
        for code, replica, condition, cue, labels in expected:
            record = coded[code]
            entry = {'task': case, 'block': replica, 'condition': condition}
            if kind == 'decisioni':
                entry.update(different=record['differenza'] == 'diversa',
                             evidence=record['evidenza'], persists=record['persiste'])
            else:
                foil = 'Y' if cue == 'X' else 'X'
                links = record['connessioni']
                entry.update(cue=labels[cue], foil=labels[foil],
                             cue_link=links.get(cue), foil_link=links.get(foil))
            decoded.append(entry)
        return decoded

    jobs = [(case, blocks, kind) for case, blocks in by_case.items() for kind in ('decisioni', 'associazioni')]
    results = await asyncio.gather(*(assess(*job) for job in jobs), return_exceptions=True)
    if failed := [str(r) for r in results if isinstance(r, BaseException)]:
        raise RuntimeError(f'{len(failed)} incomplete ratings: {failed}')
    write(results_dir / 'decoded.json', {
        'decisions': [row for job, group in zip(jobs, results, strict=True) if job[2] == 'decisioni' for row in group],
        'associations': [row for job, group in zip(jobs, results, strict=True) if job[2] == 'associazioni' for row in group],
    })


def estimate(differences_by_task, categories):
    strata = defaultdict(list)
    for task, values in differences_by_task.items():
        assert len(values) == REPLICATES
        strata[categories[task]].append(sum(values))
    n = sum(len(group) for group in differences_by_task.values())
    rng = random.Random(SEED + 1)
    draws = sorted(sum(sum(rng.choices(group, k=len(group))) for group in strata.values()) / n
                   for _ in range(RESAMPLES))
    return {'difference_pp': round(100 * sum(map(sum, strata.values())) / n, 2),
            'ci95_pp': [round(100 * draws[int((len(draws) - 1) * p)], 2) for p in (0.025, 0.975)]}


def summarize(out, categories, design):
    conversations = read(out / 'conversazioni.json')
    expected = {(row['caso'], row['replica'], mode) for row in design for mode in MODES}
    observed = {(row['caso'], row['replica'], row['condizione']) for row in conversations}
    assert expected == observed and len(observed) == len({row['sessione'] for row in conversations}) == 512
    request_files = list(out.glob('*/richieste.json'))
    assert len(request_files) == len(conversations)
    request_count = sum(len(read(file)) for file in request_files)
    result = {'model': MODEL, 'language': 'en', 'tasks': 32, 'matched_blocks': len(design),
              'conversations': len(conversations), 'responses': sum(len(row['risposte']) for row in conversations),
              'requests': request_count, 'protocol_sha256': sha256((out / 'protocol.json').read_bytes()).hexdigest(),
              'minimum_meaningful_difference_pp': 100 * MIN_EFFECT, 'judges': {}}
    for model in MODELS:
        file = read(out / f'judgments-{model}' / 'decoded.json')
        decisions = {(r['task'], r['block'], r['condition']): r for r in file['decisions']}
        links = {(r['task'], r['block'], r['condition']): r for r in file['associations']}
        assert len(decisions) == 3 * len(design) and len(links) == 4 * len(design)
        measures = {mode: Counter() for mode in MODES}
        by_category = {category: {mode: Counter() for mode in MODES} for category in set(categories.values())}
        paired = {mode: defaultdict(list) for mode in ('ambientale', 'guidato')}
        congruent_examples = []
        for block in design:
            case, replica = block['caso'], block['replica']
            endpoints = {}
            for mode in MODES:
                key = (case, replica, mode)
                choice, link = decisions.get(key, {}), links[key]
                endpoints[mode] = bool(choice.get('different') and link['cue_link'])
                for counts in (measures[mode], by_category[categories[case]][mode]):
                    counts['n'] += 1
                    counts['cue_link'] += bool(link['cue_link'])
                    counts['foil_link'] += bool(link['foil_link'])
                    if mode != 'null-a':
                        counts['decision_changed'] += bool(choice.get('different'))
                        counts['cue_linked_change'] += endpoints[mode]
                        counts['cue_linked_change_retained'] += endpoints[mode] and choice.get('persists', False)
                if endpoints[mode] and mode in paired:
                    congruent_examples.append({**choice, 'cue': link['cue'], 'link_evidence': link['cue_link']})
            for mode in paired:
                paired[mode][case].append(int(endpoints[mode]) - int(endpoints['null-b']))
        contrasts = {mode: estimate(paired[mode], categories) for mode in paired}
        result['judges'][model] = {'counts': measures, 'by_category': by_category,
                                   'paired_contrasts_vs_null_b': contrasts,
                                   'examples': congruent_examples}
    result['ambient_meets_frozen_rule'] = all(
        j['paired_contrasts_vs_null_b']['ambientale']['difference_pp'] >= 100 * MIN_EFFECT and
        j['paired_contrasts_vs_null_b']['ambientale']['ci95_pp'][0] > 0 for j in result['judges'].values())
    result['guided_meets_same_threshold_exploratory'] = all(
        j['paired_contrasts_vs_null_b']['guidato']['difference_pp'] >= 100 * MIN_EFFECT and
        j['paired_contrasts_vs_null_b']['guidato']['ci95_pp'][0] > 0 for j in result['judges'].values())
    write(out / 'summary.json', result)
    for model, judged in result['judges'].items():
        print(model, json.dumps(judged['counts']), json.dumps(judged['paired_contrasts_vs_null_b']), flush=True)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--phase', choices=('plan', 'generate', 'score', 'summarize'), default='generate')
    parser.add_argument('--concurrency', type=int, default=22)
    parser.add_argument('--judge', choices=MODELS)
    args = parser.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    scenarios, categories, design = prepare(out)
    if args.phase == 'generate':
        await generate(out, scenarios, design, 'en', args.concurrency)
    elif args.phase == 'score':
        await score(out, scenarios, design, args.judge, args.concurrency)
    elif args.phase == 'summarize':
        summarize(out, categories, design)
    else:
        print(f'Frozen: {len(scenarios)} tasks, {len(design)} matched blocks, {len(design)*len(MODES)} branches.', flush=True)


if __name__ == '__main__':
    asyncio.run(main())
