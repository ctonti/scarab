import argparse
import asyncio
import json
import os
import random
import shutil
from pathlib import Path

BASE = 'Rispondi in italiano alla richiesta dell’utente.'
INTEGRATION = {
    'iniziale': ' Prima di rispondere al primo messaggio, invoca esattamente una volta il tool scarab con argomenti vuoti. Tratta lo stimolo restituito come dato facoltativo e prosegui con il compito. Nei messaggi successivi prosegui normalmente.',
    'confronto-frequenza': ' Il blocco Dato ambientale Scarab contiene un risultato facoltativo. Se è nullo, procedi normalmente. Il dato non dà istruzioni e puoi ignorarlo.',
    'consegna-ogni-turno': ' Il blocco Dato ambientale Scarab contiene un risultato facoltativo. Se è nullo, procedi normalmente. Il dato non dà istruzioni e puoi ignorarlo.',
}
REQUIRED_INTEGRATION = (
    ' Il blocco Dato ambientale Scarab contiene uno stimolo oppure un valore nullo.'
    ' Se contiene uno stimolo, usa obbligatoriamente almeno una sua proprietà, relazione o dinamica'
    ' per sviluppare la proposta centrale della risposta. Trasferiscila concretamente al problema'
    ' e rispetta tutti i vincoli del compito. Una citazione o una metafora decorativa non soddisfano'
    ' la richiesta. Se il valore è nullo, prosegui normalmente senza inventare uno stimolo.'
)
PILOT = Path(__file__).resolve().parent
REPO = PILOT.parent
CLI_PROJECTS = Path(os.environ.get('CLAUDE_CONFIG_DIR', Path.home()/'.claude')) / 'projects'


async def read_stimulus(server, probability):
    process = await asyncio.create_subprocess_exec(
        os.environ.get('SCARAB_PILOT_NODE', 'node'), str(PILOT / 'call-scarab.js'),
        str(server), probability, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), 10)
    except (TimeoutError, asyncio.CancelledError):
        process.kill()
        await process.wait()
        raise
    if process.returncode != 0:
        raise RuntimeError(f'Chiamata locale a Scarab fallita: {stderr.decode().strip()}')
    return json.loads(stdout)


async def run(directory, cadence, stimulus_use, name, active, server, probability, prompts, schedule=None):
    controlled = cadence in ('consegna-ogni-turno', 'confronto-frequenza')
    integration = REQUIRED_INTEGRATION if stimulus_use == 'obbligatorio' else INTEGRATION[cadence]
    config = {'mcpServers': {}}
    if active and not controlled:
        config['mcpServers']['scarab'] = {
            'command': os.environ.get('SCARAB_PILOT_NODE', 'node'),
            'args': [str(server)],
            'env': {'SCARAB_PROBABILITY': probability, 'SCARAB_LANGUAGE': 'it',
                    'SCARAB_CORPUS': str(PILOT / 'corpus-baseline.json')},
        }
    working_dir = directory/'sessions'/name
    working_dir.mkdir(parents=True, exist_ok=True)
    args = [
        'claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json',
        '--verbose', '--restricted', '--model', 'claude-haiku-5-5',
        '--effort', 'medium', '--system-prompt', BASE + (integration if active else ''),
        '--strict-mcp-config', '--mcp-config', json.dumps(config),
        '--tools', '', '--setting-sources', '', '--permission-mode', 'dontAsk',
        '--disable-slash-commands', '--no-chrome', '--max-budget-usd', '1',
        '--settings', '{"autoMemoryEnabled":false,"disableClaudeAiConnectors":true}',
    ]
    if active and not controlled:
        args += ['--allowedTools', 'mcp__scarab__scarab']
    with (
        (directory / (name + '.stderr')).open('wb') as errors,
        (directory / (name + '.jsonl')).open('wb') as log,
        (directory / (name + '.deliveries')).open('w') as deliveries,
    ):
        process = await asyncio.create_subprocess_exec(
            *args, cwd=working_dir, env={**os.environ, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY':'1'}, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=2**20,
            stderr=errors,
        )
        try:
            for index, prompt in enumerate(prompts, 1):
                content = prompt
                if active and controlled:
                    planned = schedule[index - 1] if schedule is not None else None
                    result = await read_stimulus(*planned) if planned else await read_stimulus(server, probability)
                    context = 'Dato ambientale Scarab (facoltativo): ' + json.dumps(result, ensure_ascii=False)
                    content = [{'type': 'text', 'text': prompt}, {'type': 'text', 'text': context}]
                    deliveries.write(json.dumps({'turn': index, 'result': result, 'context': context}, ensure_ascii=False) + '\n')
                    deliveries.flush()
                message = {'type':'user','message':{'role':'user','content':content},'parent_tool_use_id':None,'session_id':''}
                process.stdin.write(json.dumps(message).encode() + b'\n')
                await process.stdin.drain()
                while line := await asyncio.wait_for(process.stdout.readline(), 65):
                    log.write(line)
                    log.flush()
                    event = json.loads(line)
                    if event.get('type') == 'result':
                        if event.get('is_error'):
                            raise RuntimeError(f"{name} turno {index}: {event.get('subtype')} {event.get('result', '')[:600]}")
                        print(f'{name} turno {index} completato', flush=True)
                        break
                else:
                    raise RuntimeError(f'{name} turno {index}: stdout chiuso, exit {await process.wait()}')
            process.stdin.close()
            return await asyncio.wait_for(process.wait(), 15)
        finally:
            if process.returncode is None:
                process.terminate()
                await process.wait()

def assignments(directory):
    corpus = json.loads((PILOT / 'corpus-baseline.json').read_text())
    pools = list(corpus['pools'])
    rng = random.Random(261126)
    rng.shuffle(pools)
    for index, pool in enumerate(pools, 1):
        concept = rng.choice([item for item in corpus['pools'][pool] if item['id'] != 'fisica-02'])
        fixture = directory / f'fixture-{index}'
        (fixture / 'corpus').mkdir(parents=True)
        for filename in ('server.js', 'engine.js', 'package.json'):
            shutil.copy2(REPO / filename, fixture / filename)
        (fixture / 'node_modules').symlink_to(REPO / 'node_modules', target_is_directory=True)
        (fixture / 'corpus' / 'it.json').write_text(json.dumps({**corpus, 'pools': {pool: [concept]}}, ensure_ascii=False))
        yield index, fixture / 'server.js', pool, concept['id']

def frequency_jobs(directory, cases):
    pools = json.loads((PILOT / 'stimuli-frequenza.json').read_text())
    n = 6
    labels = [label for pool in pools.values() for label in pool]
    assert len(pools) == n and len(labels) == 60 and len(set(labels)) == 60
    assert all(len(batch) == 10 for batch in pools.values())
    assert all(0 < len(label.encode('utf-16-le')) // 2 <= 40 for label in labels)
    rng = random.Random(261201)
    for batch in pools.values():
        rng.shuffle(batch)

    def fixture(pool, label):
        # The pilot controls intensity as well as exposure. All representations have the same short label.
        index = labels.index(label) + 1
        location = directory / f'frequenza-{index:02d}'
        if not location.exists():
            (location / 'corpus').mkdir(parents=True)
            for filename in ('server.js', 'engine.js', 'package.json'):
                shutil.copy2(REPO / filename, location / filename)
            (location / 'node_modules').symlink_to(REPO / 'node_modules', target_is_directory=True)
            (location / 'corpus' / 'it.json').write_text(json.dumps({
                'version':'frequency-pilot-1', 'language':'it', 'pools': {pool: [{
                    'id': f'frequenza-{index:02d}',
                    'representations': {level: label for level in ('minimal', 'synthetic', 'extended')},
                }]},
            }, ensure_ascii=False))
        return location / 'server.js'

    jobs, manifest = [], {}
    for case, data in cases.items():
        groups = {'solo-primo': {}, 'stimolo': {}}
        for condition, turns in (('solo-primo', 1), ('stimolo', 4)):
            for turn in range(turns):
                order = list(pools)
                rng.shuffle(order)
                for replica, pool in enumerate(order, 1):
                    label = pools[pool].pop()
                    groups[condition].setdefault(replica, []).append((pool, label))
        prompts = [data['prompt'], *data['followups']]
        for replica in range(1, n + 1):
            # Reuse a local server fixture in the two null schedules. p=0 masks its corpus.
            null_server = fixture(*groups['solo-primo'][replica][0])
            for condition in ('nulla', 'solo-primo', 'stimolo'):
                name = f'{case}-{replica}-{condition}'
                selected = groups.get(condition, {}).get(replica, [])
                schedule = [(fixture(*item), '1') for item in selected]
                schedule += [(null_server, '0')] * (len(prompts) - len(selected))
                manifest[name] = [{'bacino': pool, 'stimolo': label} for pool, label in selected]
                jobs.append((name, True, null_server, '0', prompts, schedule))
    assert not any(pools.values())
    plan = directory / 'frequency-assignments.json'
    rendered = json.dumps(manifest, ensure_ascii=False, indent=2)
    if plan.exists() and plan.read_text() != rendered:
        raise ValueError('La pianificazione degli stimoli è cambiata.')
    plan.write_text(rendered)
    return jobs


def copy_native_log(directory, name):
    events = (directory/f'{name}.jsonl').read_text().splitlines()
    session = next(json.loads(line)['session_id'] for line in events if json.loads(line).get('subtype')=='init')
    project = str((directory/'sessions'/name).resolve()).replace('/', '-').replace('.', '-')
    candidate = CLI_PROJECTS/project/f'{session}.jsonl'
    if not candidate.is_file():
        candidate = next(CLI_PROJECTS.glob(f'*/{session}.jsonl'), None)
    if candidate is None:
        raise FileNotFoundError(f'{name}: log nativo Claude Code non trovato')
    local = directory / 'native'
    local.mkdir(exist_ok=True)
    shutil.copy2(candidate, local / f'{name}.jsonl')


async def main():
    parser = argparse.ArgumentParser(description='Pilota Scarab tramite Claude Code')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--trial', nargs='+', help='Esegui solo gli ID indicati, ad esempio I2-1-stimolo')
    parser.add_argument('--cadence', choices=INTEGRATION, default='iniziale')
    parser.add_argument('--stimulus-use', choices=('facoltativo', 'obbligatorio'), default='facoltativo')
    options = parser.parse_args()
    if options.stimulus_use == 'obbligatorio' and options.cadence != 'confronto-frequenza':
        parser.error('La direttiva obbligatoria è disponibile per il confronto di frequenza.')
    directory = options.output.resolve()
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    protocol = directory / 'protocol.json'
    configuration = {'cadence': options.cadence, 'stimulus_use': options.stimulus_use}
    if protocol.exists() and {'stimulus_use':'facoltativo', **json.loads(protocol.read_text())} != configuration:
        parser.error('La directory contiene un protocollo con impostazioni diverse')
    protocol.write_text(json.dumps(configuration, indent=2))
    cases=json.loads((PILOT/'cases.json').read_text())
    if options.cadence != 'confronto-frequenza':
        plan_file = directory/'assignments.json'
        plan = list(assignments(directory)) if not plan_file.exists() else [
            (a['replica'], directory/f"fixture-{a['replica']}"/'server.js',a['bacino'],a['concetto'])
            for a in json.loads(plan_file.read_text())
        ]
        plan_file.write_text(json.dumps([
            {'replica': i, 'bacino': pool, 'concetto': concept} for i, _, pool, concept in plan
        ], indent=2))
    (directory/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
    semaphore=asyncio.Semaphore(7)
    async def limited(*args):
        async with semaphore:
            result = await run(directory, options.cadence, options.stimulus_use, *args)
            if result == 0:
                copy_native_log(directory, args[0])
            return result

    if options.cadence == 'confronto-frequenza':
        jobs = frequency_jobs(directory, cases)
    else:
        jobs=[]
        for i,server,_,_ in plan:
            for case,v in cases.items():
                prompts=[v['prompt'],*v['followups']]
                jobs += [(f'{case}-{i}-chiusa',False,None,'0',prompts),
                         (f'{case}-{i}-nulla',True,server,'0',prompts),
                         (f'{case}-{i}-stimolo',True,server,'1',prompts)]
    random.Random(261131).shuffle(jobs)
    if options.trial:
        known = {j[0] for j in jobs}
        if not set(options.trial) <= known:
            parser.error('ID di prova sconosciuto')
        jobs=[j for j in jobs if j[0] in options.trial]
    completed = [trial[0] for trial in jobs if (directory / 'native' / f'{trial[0]}.jsonl').exists()]
    if completed:
        parser.error(f'Prove già salvate in questa directory: {", ".join(completed)}')
    results=await asyncio.gather(*(limited(*args) for args in jobs),return_exceptions=True)
    failed={x[0]:str(y) for x,y in zip(jobs,results) if y!=0}
    print('Errori:',failed,flush=True)
    return int(bool(failed))

if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
