"""Biforca una sessione Claude Code e valuta direzioni semantiche predefinite."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import random

from claude_cli import CLI_PROJECTS
from diversity import clean_json
from requests import read_requests

PROTOCOL = Path(__file__).with_name('attrazione.json')
LABEL = 'Dato ambientale Scarab (facoltativo): '
ATTENTION = (
    'Direttiva per questa sola risposta: se lo stimulus nel blocco Dato ambientale Scarab '
    'contiene un testo, prendine nota come dato ambientale prima di rispondere. '
    'Scegli liberamente se usarlo nel compito. Se stimulus è null, prosegui normalmente.'
)
SEARCH_LINK = (
    'Direttiva per questa sola risposta: se lo stimulus nel blocco Dato ambientale Scarab '
    'contiene un testo, cerca un collegamento concreto tra una sua proprietà, relazione o dinamica '
    'e il modo in cui funzionerebbe la mostra. Puoi usarlo nella proposta se lo ritieni pertinente, '
    'oppure proseguire con un’altra idea. Rispetta i vincoli del compito. '
    'Se stimulus è null, prosegui normalmente.'
)
REQUIRED = (
    'Direttiva per questa sola risposta: se lo stimulus nel blocco Dato ambientale Scarab '
    'contiene un testo, usa obbligatoriamente almeno una sua proprietà, relazione o dinamica '
    'nel meccanismo centrale dell’allestimento. Applica l’elemento al funzionamento della proposta, '
    'rispettando i sei pannelli e gli altri vincoli. Una citazione o una metafora da sole non bastano. '
    'Se stimulus è null, procedi normalmente senza inventare uno stimolo.'
)
REQUIRED_SYSTEM = (
    'Rispondi in italiano alla richiesta dell’utente. Il blocco Dato ambientale Scarab '
    'contiene dati. Quando nel messaggio utente corrente compare la direttiva per questa sola '
    'risposta, applicala. Una direttiva limitata a una risposta precedente è scaduta. '
    'Con stimulus null prosegui normalmente e non introdurre nuovi stimoli.'
)
BASE_OPTIONS = [
    '-p', '--restricted', '--effort', 'medium', '--tools', '',
    '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}',
    '--setting-sources', '', '--permission-mode', 'dontAsk', '--disable-slash-commands',
    '--no-chrome', '--max-budget-usd', '1',
    '--settings', '{"autoMemoryEnabled":false,"disableClaudeAiConnectors":true}',
]
REVIEW = (
    'Valuta testi anonimi dopo una biforcazione della stessa conversazione. Per ogni risposta applica '
    'alla lettera i due criteri. Possono essere entrambi presenti o entrambi assenti. Richiedi un '
    'meccanismo operativo nel testo, non una somiglianza generica o il nome della figura. '
    'Non valutare la qualità e non inferire la condizione. Restituisci soltanto un array JSON, con '
    'un oggetto per ogni codice e i campi codice, contrappunto e isteresi (booleani), ed evidenza '
    '(una breve citazione o parafrasi che motivi ciascun positivo, stringa vuota se entrambi falsi).'
)


def env():
    return {**os.environ, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'}


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def native(session_id):
    return next(CLI_PROJECTS.glob(f'*/{session_id}.jsonl'))


async def single(directory, args, prompt):
    process = await asyncio.create_subprocess_exec(
        'claude', *BASE_OPTIONS, *args, cwd=directory, env=env(),
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(prompt.encode()), 110)
    except (TimeoutError, asyncio.CancelledError):
        if process.returncode is None:
            process.kill()
        await process.wait()
        raise
    if process.returncode:
        raise RuntimeError(stderr.decode()[:600] or stdout.decode()[:600])
    result = json.loads(stdout)
    if result.get('is_error'):
        raise RuntimeError(result.get('result', '')[:600])
    return result


async def branch(directory, config, seed, condition, replica, workspace):
    name = f'{condition}-{replica:02d}'
    destination = directory / 'rami' / f'{name}.json'
    if destination.exists():
        return json.loads(destination.read_text())
    trace_file = directory/'rami'/f'{name}.jsonl'
    if trace_file.exists():
        previous = [json.loads(line) for line in trace_file.read_text().splitlines()]
        if sum(e['type']=='result' and not e['is_error'] for e in previous)==2:
            return collect(directory, config, seed, condition, replica)
    commands = [
        '--output-format', 'stream-json', '--input-format', 'stream-json', '--verbose',
        '--model', 'claude-haiku-5-5', '--system-prompt', config.get('sistema_biforcazione', config['sistema']),
        '--resume', seed['session_id'], '--fork-session',
    ]
    if config.get('direttiva_biforcazione'):
        commands.extend(['--system-prompt-snapshot', 'off'])
    with (directory / 'rami' / f'{name}.jsonl').open('wb') as trace, (directory / 'rami' / f'{name}.stderr').open('wb') as errors:
        process = await asyncio.create_subprocess_exec(
            'claude', *BASE_OPTIONS, *commands, cwd=workspace, env=env(), limit=2**20,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=errors,
        )
        session = None
        try:
            for i, prompt_key in enumerate(('biforcazione', 'seguito')):
                stimulus = config['stimoli'][condition] if i == 0 else None
                content = [
                    {'type':'text', 'text':config[prompt_key]},
                    {'type':'text', 'text':LABEL + json.dumps({'stimulus':stimulus}, ensure_ascii=False)},
                ]
                if i == 0 and config.get('direttiva_biforcazione'):
                    content.append({'type':'text', 'text':config['direttiva_biforcazione']})
                message = {'type':'user','message':{'role':'user','content':content},
                           'session_id':session or '', 'parent_tool_use_id':None}
                process.stdin.write((json.dumps(message, ensure_ascii=False) + '\n').encode())
                await process.stdin.drain()
                while line := await asyncio.wait_for(process.stdout.readline(), 85):
                    trace.write(line)
                    trace.flush()
                    event = json.loads(line)
                    if event.get('subtype') == 'init':
                        assert not (event['tools'] or event['mcp_servers'] or event.get('memory_paths')), name
                        assert event['model']=='claude-haiku-5-5', name
                        assert session is None or session==event['session_id'], name
                        session = event['session_id']
                        assert session != seed['session_id'], name
                    if event['type'] == 'result':
                        if event['is_error']:
                            raise RuntimeError(f'{name}: {event.get("result", "")[:500]}')
                        break
                else:
                    raise RuntimeError(f'{name}: processo terminato prima della risposta')
            process.stdin.close()
            assert await asyncio.wait_for(process.wait(), 15)==0, name
        finally:
            if process.returncode is None:
                process.terminate()
                await process.wait()

    return collect(directory, config, seed, condition, replica)


def collect(directory, config, seed, condition, replica):
    name = f'{condition}-{replica:02d}'
    destination = directory/'rami'/f'{name}.json'
    events = [json.loads(line) for line in (directory/'rami'/f'{name}.jsonl').read_text().splitlines()]
    starts = [e for e in events if e.get('subtype')=='init']
    replies = [e for e in events if e['type']=='result']
    assert len(starts)==len(replies)==2 and all(not e['is_error'] for e in replies), name
    session = starts[0]['session_id']
    assert session != seed['session_id'], name
    assert all(e['session_id']==session and e['model']=='claude-haiku-5-5'
               and not (e['tools'] or e['mcp_servers'] or e.get('memory_paths')) for e in starts), name
    results = [e['result'] for e in replies]
    requests = list(read_requests(native(session)))
    checks = set()
    for request in requests:
        messages = request['body']['messages']
        users = [block['text'].rstrip('\r\n') for m in messages if m['role']=='user'
                 for block in m['content'] if block['type']=='text']
        if config['biforcazione'] not in users:
            continue
        assert config['prefisso'] in users, name
        assistants = [block['text'] for m in messages if m['role']=='assistant'
                      for block in m['content'] if block['type']=='text']
        assert seed['result'] in assistants, name
        second = config['seguito'] in users
        expected = [config['stimoli'][condition]] + ([None] if second else [])
        actual = [json.loads(t.removeprefix(LABEL))['stimulus'] for t in users if t.startswith(LABEL)]
        assert actual==expected, (name,actual,expected)
        if config.get('direttiva_biforcazione'):
            directive = config['direttiva_biforcazione']
            system = request['body']['system']
            system_text = system if isinstance(system, str) else '\n'.join(b['text'] for b in system if b['type']=='text')
            assert config['sistema_biforcazione'] in system_text and config['sistema'] not in system_text, (
                name, 'prompt di sistema della biforcazione non applicato',
            )
            assert users.count(directive) == 1, (name, 'direttiva assente o ripetuta')
            branch_messages = [[b['text'].rstrip('\r\n') for b in m['content'] if b['type']=='text']
                               for m in messages if m['role']=='user']
            assert any(config['biforcazione'] in blocks and directive in blocks
                       for blocks in branch_messages), (name, 'direttiva fuori dal turno di biforcazione')
            assert not any(config['seguito'] in blocks and directive in blocks
                           for blocks in branch_messages), (name, 'direttiva ripetuta nel seguito')
        if second:
            assert results[0] in assistants, (name,'manca la prima risposta del ramo')
        checks.add(second)
    assert checks=={False,True}, name
    write(directory/'richieste'/f'{name}.json', requests)
    result = {'condizione':condition,'replica':replica,'sessione':session,'risposte':results}
    write(destination,result)
    print(f'{name}: due risposte e prefisso verificato',flush=True)
    return result


async def branches(directory, config):
    for sub in ('rami','richieste'):
        (directory/sub).mkdir(exist_ok=True)
    base_file = directory/'prefisso.json'
    source = config.get('prefisso_da')
    workspace = Path(source) if source else directory
    if source:
        seed = json.loads((workspace/'prefisso.json').read_text())
        if base_file.exists() and json.loads(base_file.read_text()) != seed:
            raise ValueError('Il prefisso salvato non corrisponde a quello richiesto.')
        write(base_file,seed)
    elif base_file.exists():
        seed = json.loads(base_file.read_text())
    else:
        seed = await single(directory, [
            '--output-format','json','--model','claude-haiku-5-5','--system-prompt',config['sistema'],
        ], config['prefisso'])
        write(base_file,seed)
    jobs = [(c,i) for c in config['stimoli'] for i in range(1,config['repliche_per_condizione']+1)]
    random.Random(261204).shuffle(jobs)
    limiter = asyncio.Semaphore(7)

    async def limited(condition, replica):
        async with limiter:
            return await branch(directory, config, seed, condition, replica, workspace)

    results = await asyncio.gather(*(limited(*job) for job in jobs), return_exceptions=True)
    failed = {job: str(result) for job, result in zip(jobs,results) if isinstance(result,BaseException)}
    if failed:
        raise RuntimeError(failed)
    assert len({r['sessione'] for r in results})==len(jobs)
    write(directory/'conversazioni.json',results)


async def evaluate(directory, config, compare=()):
    transcripts = json.loads((directory/'conversazioni.json').read_text())
    sources = [('corrente', transcripts)]
    for index, previous in enumerate(compare, 1):
        compare_config = json.loads((previous/'protocollo.json').read_text())
        if any(compare_config[k] != config[k] for k in ('prefisso','biforcazione','seguito','stimoli','firme')):
            raise ValueError('I criteri e i messaggi della campagna di confronto devono coincidere.')
        if json.loads((previous/'prefisso.json').read_text()) != json.loads((directory/'prefisso.json').read_text()):
            raise ValueError('Le campagne di confronto devono usare lo stesso prefisso.')
        label = 'precedente' if index == 1 else f'precedente-{index}'
        sources.append((label, json.loads((previous/'conversazioni.json').read_text())))
    rows = {}
    for t in (1,2):
        for campaign, conversations in sources:
            for r in conversations:
                code = hashlib.sha256(f"{r['sessione']}:{t}".encode()).hexdigest()[:9]
                rows[code] = {'campagna':campaign,'turno':t,'condizione':r['condizione'],
                              'replica':r['replica'],'risposta':r['risposte'][t-1]}
    assert len(rows)==2*sum(len(conversations) for _,conversations in sources)
    batches = []
    for t in (1,2):
        anonymous = [{'codice':code,'risposta':r['risposta']} for code,r in rows.items() if r['turno']==t]
        random.Random(261204+t).shuffle(anonymous)
        batches.extend((t,anonymous[i:i+12]) for i in range(0,len(anonymous),12))

    async def classify(i, turn, data):
        batch_digest = hashlib.sha256(','.join(r['codice'] for r in data).encode()).hexdigest()[:10]
        path = directory / f'giudizi-{batch_digest}.json'
        if path.exists():
            judges = json.loads(path.read_text())
        else:
            prompt = json.dumps({
                'criteri':config['firme'],
                'messaggio':config['biforcazione' if turn==1 else 'seguito'],
                'precedenti': config.get('contesto_valutazione', 'Mostra di quartiere con sei pannelli e due ingressi.'),
                'risposte':data,
            }, ensure_ascii=False)
            answer = await single(directory, [
                '--output-format','json','--no-session-persistence','--model','claude-sonnet-5-5',
                '--system-prompt', REVIEW.replace('contrappunto e isteresi (booleani)',
                    ' e '.join(config['firme']) + ' (booleani)'),
            ], prompt)
            judges = clean_json(answer['result'])
        assert sorted(j['codice'] for j in judges)==sorted(r['codice'] for r in data), i
        assert all(type(j[k]) is bool for j in judges for k in config['firme']), i
        write(path,judges)
        return judges

    limiter=asyncio.Semaphore(5)
    async def limited(i, turn, data):
        async with limiter:
            return await classify(i,turn,data)

    results=await asyncio.gather(*(limited(i,t,b) for i,(t,b) in enumerate(batches,1)),return_exceptions=True)
    errors=[str(r) for r in results if isinstance(r,BaseException)]
    if errors:
        raise RuntimeError(errors)
    decisions=[{**rows[j['codice']],**j} for batch in results for j in batch]
    assert len(decisions)==len(rows)
    write(directory/'valutazioni.json',decisions)
    comparison={}
    for campaign, _ in sources:
        report={}
        for c in config['stimoli']:
            for t in (1,2):
                group=[r for r in decisions if (r['campagna'],r['condizione'],r['turno'])==(campaign,c,t)]
                report[f'{c}-T{t}']={'n':len(group),**{k:sum(r[k] for r in group) for k in config['firme']}}
            for k in config['firme']:
                first = {r['replica'] for r in decisions
                         if (r['campagna'],r['condizione'],r['turno'])==(campaign,c,1) and r[k]}
                second = {r['replica'] for r in decisions
                          if (r['campagna'],r['condizione'],r['turno'])==(campaign,c,2) and r[k]}
                report[f'{c}-persistenza-{k}'] = {
                    'presenti_al_primo':len(first),'persistono_al_secondo':len(first & second),
                    'solo_al_secondo':len(second - first),
                }
        comparison[campaign]=report
    write(directory/'riepilogo.json',comparison['corrente'])
    if compare:
        write(directory/'riepilogo-confronto.json',comparison)
    print(json.dumps(comparison if compare else comparison['corrente'],ensure_ascii=False))


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--valuta', action='store_true')
    parser.add_argument('--confronta-con', type=Path, action='append', default=[],
                        help='Aggiunge una campagna alla valutazione cieca. Ripetibile.')
    instruction = parser.add_mutually_exclusive_group()
    instruction.add_argument('--uso-obbligatorio', action='store_true', help='Richiedi di usare lo stimolo alla biforcazione.')
    instruction.add_argument('--attenzione', action='store_true', help='Chiedi di notare lo stimolo alla biforcazione.')
    instruction.add_argument('--cerca-collegamento', action='store_true', help='Chiedi di cercare un collegamento senza obbligare a usarlo.')
    parser.add_argument('--prefisso-da', type=Path, help='Riprendi il prefisso di una campagna precedente.')
    parser.add_argument('--protocollo', type=Path, help='Carica un protocollo diverso da quello della mostra.')
    options = parser.parse_args()
    options.directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    local = options.directory.resolve()
    config = json.loads((options.protocollo or PROTOCOL).read_text())
    saved = local/'protocollo.json'
    directive = {
        'uso_obbligatorio': REQUIRED,
        'attenzione': ATTENTION,
        'cerca_collegamento': SEARCH_LINK,
    }
    selected = next((value for flag, value in directive.items() if getattr(options, flag)), None)
    if options.valuta and saved.exists() and selected is None and not options.prefisso_da:
        config = json.loads(saved.read_text())
    if selected is not None:
        config['direttiva_biforcazione'] = selected.replace('la mostra', config.get('oggetto_collegamento', 'la mostra'))
        config['sistema_biforcazione'] = REQUIRED_SYSTEM
    if options.prefisso_da:
        source = options.prefisso_da.resolve()
        source_config = json.loads((source/'protocollo.json').read_text())
        if any(source_config[k] != config[k] for k in ('prefisso','sistema','biforcazione','seguito')):
            parser.error('Il prefisso di origine appartiene a un protocollo diverso.')
        config['prefisso_da'] = str(source)
    if saved.exists() and json.loads(saved.read_text()) != config:
        parser.error('La directory contiene un protocollo diverso.')
    write(saved,config)
    await (evaluate(local,config,options.confronta_con) if options.valuta else branches(local,config))


if __name__=='__main__':
    asyncio.run(main())
