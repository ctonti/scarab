"""Confronta due seguiti a parità di prima risposta, con o senza lo stimolo esplicito."""
import argparse
import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
from uuid import uuid4, uuid5, NAMESPACE_URL

from attraction import BASE_OPTIONS, LABEL, REVIEW, env, native, single, write
from diversity import clean_json
from requests import read_requests


def result_block(value):
    return LABEL + json.dumps({'stimulus': value}, ensure_ascii=False)


def text_blocks(*lines):
    return [{'type': 'text', 'text': text} for text in lines]


def read(path):
    return json.loads(path.read_text())


def make_history(origin, seed, config, keep):
    stimulus = config['stimoli'][origin['condizione']] if keep else None
    return [
        {'role': 'user', 'content': config['prefisso']},
        {'role': 'assistant', 'content': text_blocks(seed['result'])},
        {'role': 'user', 'content': text_blocks(config['biforcazione'], result_block(stimulus),
                                                config['direttiva_biforcazione'])},
        {'role': 'assistant', 'content': text_blocks(origin['risposte'][0])},
    ]


def write_history(directory, origin, mode, uid, messages):
    original = native(origin['sessione'])
    dest = original.parent / f'{uid}.jsonl'
    if dest.exists():
        records = [json.loads(line) for line in dest.read_text().splitlines()]
        before = [e['message'] for e in records if e['type'] in ('user','assistant')]
        if before[:len(messages)] != messages:
            raise ValueError(f'{mode}: cronologia già presente ma differente')
        return
    owner = next(e for e in map(json.loads, original.read_text().splitlines()) if e['type']=='session-owner')
    owner = {**owner, 'sessionId':uid}
    cwd = str(directory)
    parent = None
    with dest.open('x') as f:
        f.write(json.dumps(owner) + '\n')
        for message in messages:
            record_id = str(uuid4())
            record = {'parentUuid':parent, 'isSidechain':False,
                      'timestamp':datetime.now(timezone.utc).isoformat(),
                      'userType':'external', 'entrypoint':'sdk-cli', 'cwd':cwd, 'sessionId':uid,
                      'version':'2.1.319', 'gitBranch':'HEAD', 'type':message['role'],
                      'uuid':record_id,'message':message}
            f.write(json.dumps(record,ensure_ascii=False) + '\n')
            parent = record_id


async def follow(out, workspace, model, origin, seed, config, mode):
    name = f"{origin['condizione']}-{origin['replica']:02d}-{mode}"
    result_file = out/'risposte'/f'{name}.json'
    if result_file.exists():
        return read(result_file)
    uid = str(uuid5(NAMESPACE_URL, f'scarab:{out}:{origin["sessione"]}:{mode}'))
    history = make_history(origin, seed, config, mode=='presente')
    trace = out/'risposte'/f'{name}.jsonl'
    if trace.exists():
        raw = trace.read_bytes()
        if any(e['type']=='result' and not e['is_error'] for e in map(json.loads, raw.splitlines())):
            return collect(out,name,config,history,uid,model,origin,mode,raw)
    write_history(workspace, origin, mode, uid, history)
    args = [
        'claude', *BASE_OPTIONS, '--output-format','stream-json', '--input-format','stream-json',
        '--verbose','--model',model,'--system-prompt',config['sistema_biforcazione'],
        '--system-prompt-snapshot','off','--resume',uid,'--fork-session',
    ]
    message = {'type':'user','session_id':'','parent_tool_use_id':None,
               'message': {'role':'user','content':text_blocks(config['seguito'],result_block(None))}}
    with (out/'risposte'/f'{name}.stderr').open('wb') as stderr:
        process = await asyncio.create_subprocess_exec(
            *args,cwd=workspace,env=env(),limit=2**20,stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,stderr=stderr,
        )
        try:
            raw,_ = await asyncio.wait_for(process.communicate((json.dumps(message,ensure_ascii=False)+'\n').encode()),100)
        except (TimeoutError,asyncio.CancelledError):
            if process.returncode is None:
                process.kill()
            await process.wait()
            raise
    trace = out/'risposte'/f'{name}.jsonl'
    trace.write_bytes(raw)
    if process.returncode != 0:
        raise RuntimeError(f'{name}: {trace.with_suffix(".stderr").read_text()[:280]}')
    return collect(out,name,config,history,uid,model,origin,mode,raw)


def collect(out, name, config, history, uid, model, origin, mode, raw):
    events = [json.loads(line) for line in raw.splitlines()]
    starts = [e for e in events if e.get('subtype')=='init']
    finals = [e for e in events if e['type']=='result']
    assert len(starts)==len(finals)==1, name
    init = starts[0]
    assert not (init['tools'] or init['mcp_servers'] or init.get('memory_paths')), name
    assert init['model']==model and not finals[0]['is_error'], name
    assert init['session_id']!=uid, name
    requests = list(read_requests(native(init['session_id'])))
    assert requests,name
    for req in requests:
        body = req['body']
        msgs = body['messages']
        texts = {
            role:[b['text'].rstrip('\r\n') for m in msgs if m['role']==role
                  for b in m['content'] if b['type']=='text'] for role in ('user','assistant')
        }
        before = [b['text'] for m in history if m['role']=='assistant' for b in m['content']]
        assert texts['assistant'] == before, (name,'la prima risposta è cambiata')
        for line in (config['prefisso'],config['biforcazione'],config['direttiva_biforcazione'],config['seguito']):
            assert texts['user'].count(line)==1, (name,line)
        wanted = [history[2]['content'][1]['text'],result_block(None)]
        assert [line for line in texts['user'] if line.startswith(LABEL)]==wanted,name
        system = body['system']
        system_text = system if isinstance(system,str) else '\n'.join(b['text'] for b in system if b['type']=='text')
        assert config['sistema_biforcazione'] in system_text and not body.get('tools'),name
    result = {'condizione':origin['condizione'],'replica':origin['replica'],'modo':mode,
              'sessione':init['session_id'],'risposta':finals[0]['result']}
    write(out/'richieste'/f'{name}.json',requests)
    write(out/'risposte'/f'{name}.json',result)
    print(f'{name}: prima risposta ed esposizione verificate',flush=True)
    return result


def audit_pairs(out, origin, config):
    pairs = 0
    for row in origin:
        condition, replica = row['condizione'], row['replica']
        if condition == 'nulla':
            continue
        stem = f'{condition}-{replica:02d}'
        retained, removed = [
            read(out/'richieste'/f'{stem}-{mode}.json')[0]
            for mode in ('presente','rimosso')
        ]
        target = result_block(config['stimoli'][condition])
        blocks = [b for m in retained['body']['messages'] if m['role']=='user'
                  for b in m['content'] if b.get('text')==target]
        assert len(blocks)==1, stem
        blocks[0]['text'] = result_block(None)
        assert retained['body']==removed['body'], (stem, 'corpi diversi oltre allo stimolo')
        assert retained['anthropic_beta']==removed['anthropic_beta'], stem
        pairs += 1
    assert pairs == 24
    write(out/'audit-appaiato.json', {'coppie':pairs,
          'unica_differenza':'valore stimulus nel blocco storico del primo turno'})


async def run(out, source, config):
    origin = read(source/'conversazioni.json')
    seed = read(source/'prefisso.json')
    workspace = Path(config['prefisso_da']).resolve()
    for sub in ('risposte','richieste'):
        (out/sub).mkdir(exist_ok=True)
    jobs = [(r, m) for r in origin for m in (
        ('controllo',) if r['condizione']=='nulla' else ('presente','rimosso')
    )]
    random.Random(261205).shuffle(jobs)
    limiter = asyncio.Semaphore(8)
    async def limited(r, m):
        async with limiter:
            return await follow(out,workspace,'claude-haiku-5-5',r,seed,config,m)
    results = await asyncio.gather(*(limited(*j) for j in jobs),return_exceptions=True)
    failed = [(j[0]['condizione'],j[0]['replica'],j[1],repr(r)) for j,r in zip(jobs,results) if isinstance(r,BaseException)]
    if failed:
        raise RuntimeError(failed)
    assert len(results)==len({r['sessione'] for r in results})==60
    audit_pairs(out,origin,config)
    write(out/'seguiti.json',results)


async def evaluate(out, source, config):
    originals = read(source/'valutazioni.json')
    initial = {(r['condizione'],r['replica']):r for r in originals if r['campagna']=='corrente' and r['turno']==1}
    rows = {sha256(r['sessione'].encode()).hexdigest()[:9]:r for r in read(out/'seguiti.json')}
    assert len(rows)==60 and len(initial)==36
    anonymous = [{'codice':code,'risposta':r['risposta']} for code,r in rows.items()]
    random.Random(261206).shuffle(anonymous)
    limiter = asyncio.Semaphore(3)
    async def judge(i, batch):
        f = out/f'giudizi-{i}.json'
        if f.exists():
            judged = read(f)
        else:
            prompt = json.dumps({'criteri':config['firme'],'messaggio':config['seguito'],
                                 'precedenti':'Mostra di quartiere con sei pannelli e due ingressi.',
                                 'risposte':batch},ensure_ascii=False)
            async with limiter:
                answer = await single(out,['--output-format','json','--no-session-persistence',
                    '--model','claude-sonnet-5-5','--system-prompt',REVIEW],prompt)
            judged = clean_json(answer['result'])
        assert sorted(r['codice'] for r in judged)==sorted(r['codice'] for r in batch)
        assert all(type(r[k]) is bool for r in judged for k in config['firme'])
        write(f,judged)
        return judged
    groups = await asyncio.gather(*(judge(i,anonymous[j:j+12]) for i,j in enumerate(range(0,len(anonymous),12),1)))
    data = [{**rows[r['codice']],**r} for batch in groups for r in batch]
    counts = []
    for condition in config['stimoli']:
        for mode in (('controllo',) if condition=='nulla' else ('presente','rimosso')):
            group = [r for r in data if (r['condizione'],r['modo'])==(condition,mode)]
            for label in config['firme']:
                had = {r['replica'] for r in group if initial[condition,r['replica']][label]}
                kept = {r['replica'] for r in group if r[label]}
                counts.append({'condizione':condition,'modo':mode,'struttura':label,'n':len(group),
                               'prima':len(had),'persiste':len(had & kept),'dopo':len(kept)})
    paired = []
    for label in config['firme']:
        before = {i for (c,i),r in initial.items() if c==label and r[label]}
        hits = {m:{r['replica'] for r in data if r['condizione']==label and r['modo']==m and r[label]}
                for m in ('presente','rimosso')}
        a,b = hits['presente'] & before,hits['rimosso'] & before
        paired.append({'struttura':label,'n':len(before),'entrambi':len(a&b),'solo_presente':len(a-b),
                       'solo_rimosso':len(b-a),'nessuno':len(before-(a|b))})
    write(out/'valutazioni.json',data)
    write(out/'riepilogo.json',{'conteggi':counts,'persistenza_appaiata':paired})
    print(json.dumps({'conteggi':counts,'persistenza_appaiata':paired},ensure_ascii=False))


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--valuta', action='store_true')
    args = parser.parse_args()
    source,out = args.source.resolve(),args.output.resolve()
    out.mkdir(parents=True,mode=0o700,exist_ok=True)
    manifest = out/'origine.json'
    if manifest.exists() and read(manifest)!=str(source):
        parser.error('La directory ha una campagna di origine diversa.')
    write(manifest,str(source))
    config = read(source/'protocollo.json')
    await (evaluate(out,source,config) if args.valuta else run(out,source,config))


if __name__=='__main__':
    asyncio.run(main())
