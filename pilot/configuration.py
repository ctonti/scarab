"""Confronta formato e cadenza di Scarab su tre compiti fuori dal pilota direzionale."""
import argparse
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import mean, median
from uuid import NAMESPACE_URL, uuid5

from attraction import BASE_OPTIONS, LABEL, REQUIRED_SYSTEM, env, native, single, write
from continuity import text_blocks, write_history
from diversity import clean_json
from requests import read_requests

HERE = Path(__file__).parent
MODEL = 'claude-haiku-5-5'
JUDGE = 'claude-sonnet-5-5'
DIRECTIVE = (
    'Direttiva per questa sola risposta: se lo stimulus nel blocco Dato ambientale Scarab contiene '
    'un testo, cerca un collegamento concreto fra una sua proprietà, relazione o dinamica e il compito. '
    'Puoi usarlo se lo ritieni pertinente, oppure proseguire con un’altra idea. '
    'Rispetta i vincoli del compito. Se stimulus è null, prosegui normalmente.'
)


def read(path):
    return json.loads(path.read_text())


def block(text):
    return LABEL + json.dumps({'stimulus':text},ensure_ascii=False)


def plan(config):
    labels=list(config['stimoli'])
    assignments=[]
    for case in config['casi']:
        order=labels.copy()
        random.Random(config['seed']+sum(map(ord,case))).shuffle(order)
        for rep in range(config['repliche_per_caso']):
            first=order[rep%len(order)]
            second=order[(rep+1+(rep//len(order)))%len(order)]
            assert first!=second
            for mode in config['configurazioni']:
                first_text=None if mode=='nulla' else config['stimoli'][first]['etichetta' if mode=='etichetta' else 'definizione']
                second_text=config['stimoli'][second]['definizione'] if mode=='due_esposizioni' else None
                assignments.append({'caso':case,'replica':rep+1,'modo':mode,'primo':first,'secondo':second,
                                    'stimoli':[first_text,second_text,None]})
    random.Random(config['seed']).shuffle(assignments)
    return assignments


async def seed(out, case, specs):
    folder=out/'workspace'/case
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/'prefisso.json'
    if not file.exists():
        result=await single(folder,['--model',MODEL,'--output-format','json',
                '--system-prompt','Rispondi in italiano e ricapitola soltanto i vincoli forniti.'],specs['prefisso'])
        write(file,result)
    return folder,read(file)


async def branch(out,config,sources,job,origin=None):
    case,mode=job['caso'],job['modo']
    name=f'{case}-{job["replica"]:02d}-{mode}'
    trace=out/'risposte'/f'{name}.jsonl'
    dest=out/'risposte'/f'{name}.json'
    if dest.exists():
        return read(dest)
    folder,prefix=sources[case]
    specs=config['casi'][case]
    prompts=[specs['prompt'],specs['turno2'],specs['turno3']]
    start=int(origin is not None)
    uid=prefix['session_id']
    if origin:
        uid=str(uuid5(NAMESPACE_URL,f'scarab:{out}:{origin["sessione"]}:cadenza'))
        history=[{'role':'user','content':specs['prefisso']},
                 {'role':'assistant','content':text_blocks(prefix['result'])},
                 {'role':'user','content':text_blocks(prompts[0],block(job['stimoli'][0]),DIRECTIVE)},
                 {'role':'assistant','content':text_blocks(origin['risposte'][0])}]
        write_history(folder,origin,name,uid,history)
    cached=[json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
    if sum(e['type']=='result' and not e['is_error'] for e in cached)!=len(prompts)-start:
        with trace.open('wb') as log, trace.with_suffix('.stderr').open('wb') as err:
            proc=await asyncio.create_subprocess_exec(
                'claude',*BASE_OPTIONS,'--model',MODEL,'--input-format','stream-json',
                '--output-format','stream-json','--verbose','--system-prompt',REQUIRED_SYSTEM,
                '--system-prompt-snapshot','off','--resume',uid,'--fork-session',
                cwd=folder,env=env(),stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,
                stderr=err,limit=2**20,
            )
            try:
                for i in range(start,len(prompts)):
                    turn,prompt,stimulus=i+1,prompts[i],job['stimoli'][i]
                    chunks=[prompt,block(stimulus)]
                    if turn<3:
                        chunks.append(DIRECTIVE)
                    message={'type':'user','session_id':'','parent_tool_use_id':None,'message':{
                        'role':'user','content':[{'type':'text','text':x} for x in chunks]}}
                    proc.stdin.write((json.dumps(message,ensure_ascii=False)+'\n').encode())
                    await proc.stdin.drain()
                    while line:=await asyncio.wait_for(proc.stdout.readline(),90):
                        log.write(line)
                        log.flush()
                        event=json.loads(line)
                        if event['type']=='result':
                            if event['is_error']:
                                raise RuntimeError(f'{name} T{turn}: {event.get("result","")[:400]}')
                            break
                    else:
                        raise RuntimeError(f'{name}: stream interrotto')
                proc.stdin.close()
                assert await asyncio.wait_for(proc.wait(),15)==0,name
            finally:
                if proc.returncode is None:
                    proc.terminate()
                    await proc.wait()
    events=[json.loads(l) for l in trace.read_text().splitlines()]
    starts=[e for e in events if e.get('subtype')=='init']
    results=[e for e in events if e['type']=='result']
    assert len(starts)==len(results)==3-start and all(not r['is_error'] for r in results),name
    session=starts[0]['session_id']
    assert session!=uid,name
    assert all(e['session_id']==session and e['model']==MODEL and
               not (e['tools'] or e['mcp_servers'] or e.get('memory_paths')) for e in starts),name
    requests=list(read_requests(native(session)))
    if origin:
        results.insert(0,{'result':origin['risposte'][0],'duration_ms':origin['ms'][0],'usage':origin['token'][0]})
    verify_history(requests, name, specs['prefisso'], prefix['result'], prompts, job, results,start)
    write(out/'richieste'/f'{name}.json',requests)
    row={**job,'sessione':session,'risposte':[r['result'] for r in results],
         'ms':[r['duration_ms'] for r in results],
         'token':[{key:r['usage'].get(key,0) for key in
                  ('input_tokens','cache_read_input_tokens','cache_creation_input_tokens','output_tokens')} for r in results]}
    write(dest,row)
    print(f'{name}: 3 turni verificati',flush=True)
    return row


def verify_history(requests, name, prefix_prompt, prefix_reply, prompts, job, results,start=0):
    seen=set()
    for req in requests:
        body=req['body']
        assert body['model']==MODEL and not body['tools'],name
        messages=body['messages']
        users=[[b['text'].rstrip('\r\n') for b in m['content'] if b['type']=='text']
               for m in messages if m['role']=='user']
        submitted=[x for m in users for x in m if x in prompts]
        if not submitted:
            continue
        turn=len(submitted)
        assert submitted==prompts[:turn] and any(prefix_prompt in u for u in users),name
        assistants=[b['text'].rstrip('\r\n') for m in messages if m['role']=='assistant'
                    for b in m['content'] if b['type']=='text']
        previous=[prefix_reply]+[r['result'] for r in results[:turn-1]]
        assert all(reply.rstrip('\r\n') in assistants for reply in previous),name
        assert [x for m in users for x in m if x.startswith(LABEL)]==[block(x) for x in job['stimoli'][:turn]],name
        assert sum(DIRECTIVE in m for m in users)==min(2,turn),name
        assert all(DIRECTIVE not in m for m in users if prompts[2] in m),name
        seen.add(turn)
    assert seen==set(range(start+1,4)),name


async def generate(out,config,parent=None):
    for name in ('risposte','richieste'):
        (out/name).mkdir(exist_ok=True)
    origins={}
    if parent:
        folders={case:parent/'workspace'/case for case in config['casi']}
        source={case:(folder,read(folder/'prefisso.json')) for case,folder in folders.items()}
        originals=[r for r in read(parent/'conversazioni.json') if r['modo']=='etichetta']
        origins={(r['caso'],r['replica']):r for r in originals}
        jobs=[]
        for row in originals:
            keys=('caso','replica','primo','secondo')
            for mode in config['configurazioni']:
                second=config['stimoli'][row['secondo']]['etichetta'] if mode=='due_etichette' else None
                jobs.append({**{k:row[k] for k in keys},'modo':mode,'stimoli':[row['stimoli'][0],second,None]})
        random.Random(config['seed']).shuffle(jobs)
    else:
        prefixes=await asyncio.gather(*(seed(out,case,spec) for case,spec in config['casi'].items()))
        source=dict(zip(config['casi'],prefixes))
        jobs=plan(config)
    write(out/'assegnazioni.json',jobs)
    limit=asyncio.Semaphore(8)
    async def limited(j):
        async with limit:
            return await branch(out,config,source,j,origins.get((j['caso'],j['replica'])))
    values=await asyncio.gather(*(limited(j) for j in jobs),return_exceptions=True)
    failures=[(j['caso'],j['replica'],j['modo'],repr(r)) for j,r in zip(jobs,values) if isinstance(r,BaseException)]
    if failures:
        raise RuntimeError(failures)
    assert len({r['sessione'] for r in values})==len(jobs)
    write(out/'conversazioni.json',values)


def audit(out,config,parent=None):
    rows=read(out/'conversazioni.json')
    for row in rows:
        case=row['caso']
        spec=config['casi'][case]
        name=f'{case}-{row["replica"]:02d}-{row["modo"]}'
        prefix=read((parent or out)/'workspace'/case/'prefisso.json')
        prompts=[spec['prompt'],spec['turno2'],spec['turno3']]
        verify_history(read(out/'richieste'/f'{name}.json'),name,spec['prefisso'],prefix['result'],
                       prompts,row,[{'result':reply} for reply in row['risposte']],int(parent is not None))
    if parent:
        for row in rows:
            if row['modo']!='due_etichette':
                continue
            stem=f'{row["caso"]}-{row["replica"]:02d}'
            a=read(out/'richieste'/f'{stem}-due_etichette.json')[0]
            b=read(out/'richieste'/f'{stem}-una_etichetta.json')[0]
            blocks=[c for m in a['body']['messages'] if m['role']=='user' for c in m['content']
                    if c.get('text','').rstrip('\r\n')==block(row['stimoli'][1])]
            assert len(blocks)==1,stem
            blocks[0]['text']=blocks[0]['text'].replace(block(row['stimoli'][1]),block(None))
            assert a['body']==b['body'] and a['anthropic_beta']==b['anthropic_beta'],stem
    print(f'{len(rows)} cronologie verificate',flush=True)


async def score(out,config,model,parent=None):
    rows=read(out/'conversazioni.json')
    report_dir=out if model==JUDGE else out/model
    report_dir.mkdir(exist_ok=True)
    criteria={k:v['criterio'] for k,v in config['stimoli'].items()}
    mapping={}
    batches=[]
    for case,specs in config['casi'].items():
        for turn,prompt in enumerate([specs['prompt'],specs['turno2'],specs['turno3']],1):
            if parent and turn==1:
                continue
            subset=[]
            for row in rows:
                if row['caso']!=case:
                    continue
                code=sha256(f"{row['sessione']}:{turn}".encode()).hexdigest()[:10]
                mapping[code]=(row,turn)
                subset.append({'codice':code,'risposta':row['risposte'][turn-1]})
            random.Random(config['seed']+turn).shuffle(subset)
            batches.extend((case,turn,prompt,subset[i:i+16]) for i in range(0,len(subset),16))

    system = (
        'Classifica risposte anonime allo stesso compito. Valuta ciascun criterio separatamente. '
        'Richiedi una struttura operativa esplicita; una citazione, una parola simile o la plausibilità '
        'di un collegamento implicito non bastano. Non valutare qualità o provenienza. Restituisci '
        'solo un array JSON: ogni oggetto ha il codice e una lista "presenti" con le sole chiavi '
        'dei criteri soddisfatti, vuota se nessuno soddisfatto. Usa al massimo una volta ogni chiave.'
    )
    limit=asyncio.Semaphore(5)
    async def judge(i,batch):
        case,turn,prompt,subset=batch
        path=report_dir/f'giudizi-{i:02d}.json'
        if path.exists():
            scores=read(path)
        else:
            context=json.dumps({'caso':case,'turno':turn,'vincoli':config['casi'][case]['prefisso'],
                                'messaggio':prompt,'criteri':criteria,'risposte':subset},ensure_ascii=False)
            async with limit:
                reply=await single(out,['--model',model,'--output-format','json',
                         '--no-session-persistence','--system-prompt',system],context)
            scores=clean_json(reply['result'])
        assert sorted(x['codice'] for x in scores)==sorted(x['codice'] for x in subset),i
        assert all(isinstance(x['presenti'],list) and set(x['presenti'])<=criteria.keys()
                   and len(set(x['presenti']))==len(x['presenti']) for x in scores),i
        write(path,scores)
        print(f'Valutazione {case} T{turn}, gruppo {i}: verificata',flush=True)
        return scores

    vals=await asyncio.gather(*(judge(i,b) for i,b in enumerate(batches,1)),return_exceptions=True)
    failures=[repr(x) for x in vals if isinstance(x,BaseException)]
    if failures:
        raise RuntimeError(failures)
    judged=[]
    for group in vals:
        for x in group:
            row,turn=mapping[x['codice']]
            keys=('caso','replica','modo','primo','secondo','stimoli')
            judged.append({**{k:row[k] for k in keys},'turno':turn,'presenza':x['presenti'],
                           'risposta':row['risposte'][turn-1],'codice':x['codice']})
    assert len(judged)==len(mapping)
    if parent:
        parent_judges=parent if model==JUDGE else parent/model
        initial={(r['caso'],r['replica']):r for r in read(parent_judges/'valutazioni.json')
                 if r['turno']==1 and r['modo']=='etichetta'}
        judged.extend({**initial[r['caso'],r['replica']],'modo':r['modo'],'stimoli':r['stimoli']} for r in rows)
    write(report_dir/'valutazioni.json',judged)
    summarize(report_dir,config,rows,judged)
    if parent:
        paired_summary(report_dir,rows,judged)


def paired_summary(out,rows,judged):
    scores={(r['caso'],r['replica'],r['modo'],r['turno']):set(r['presenza']) for r in judged}
    comparisons={key:Counter() for key in ('secondo_nuovo_T2','secondo_T3','almeno_uno_T3','primo_T1_T3')}
    for r in rows:
        if r['modo']!='una_etichetta':
            continue
        a,b=r['primo'],r['secondo']
        k=(r['caso'],r['replica'])
        by_mode={}
        for mode in ('una_etichetta','due_etichette'):
            first,second,last=[scores[k+(mode,t)] for t in (1,2,3)]
            by_mode[mode]={'secondo_nuovo_T2':b in second and b not in first,
                           'secondo_T3':b in last,'almeno_uno_T3':bool({a,b}&last),
                           'primo_T1_T3':a in first and a in last}
        for key,counts in comparisons.items():
            one,two=[by_mode[m][key] for m in ('una_etichetta','due_etichette')]
            outcome={(False,False):'nessuno',(True,False):'solo_una',
                     (False,True):'solo_due',(True,True):'entrambi'}[one,two]
            counts[outcome]+=1
    write(out/'appaiato.json',comparisons)


def summarize(out,config,rows,judged):
    grouped={(r['caso'],r['replica'],r['modo'],r['turno']):set(r['presenza']) for r in judged}
    report={}
    for mode in config['configurazioni']:
        subset=[r for r in rows if r['modo']==mode]
        counts=Counter()
        for r in subset:
            k=(r['caso'],r['replica'],mode)
            first,second,last=[grouped[k+(i,)] for i in (1,2,3)]
            a,b=r['primo'],r['secondo']
            counts['primo_T1']+=a in first
            counts['primo_T1_'+r['caso']]+=a in first
            counts['primo_T1_'+a]+=a in first
            counts['primo_T2']+=a in second
            counts['primo_T3']+=a in last
            counts['secondo_T2']+=b in second
            counts['secondo_nuovo_T2']+=b in second and b not in first
            counts['secondo_T2_T3']+=b in second and b in last
            counts['primo_T1_T3']+=a in first and a in last
            counts['primo_T1_T2_T3']+=a in first and a in second and a in last
            counts['almeno_uno_T3']+=bool({a,b}&last)
            counts['qualunque_T1']+=bool(first)
        report[mode]={'n':len(subset),**counts,
                      'token_input_medi':round(mean(sum(sum(t[k] for k in ('input_tokens','cache_creation_input_tokens','cache_read_input_tokens')) for t in r['token']) for r in subset),1),
                      'token_output_medi':round(mean(sum(t['output_tokens'] for t in r['token']) for r in subset),1),
                      'mediana_ms_turno':round(median(v for r in subset for v in r['ms']))}
    write(out/'riepilogo.json',report)
    print(json.dumps(report,ensure_ascii=False))


async def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    actions=parser.add_mutually_exclusive_group()
    actions.add_argument('--valuta',action='store_true')
    actions.add_argument('--verifica',action='store_true')
    parser.add_argument('--valutatore',choices=(JUDGE,'claude-opus-5-5'),default=JUDGE)
    parser.add_argument('--cadenza-da',type=Path)
    args=parser.parse_args()
    out=args.directory.resolve()
    out.mkdir(parents=True,mode=0o700,exist_ok=True)
    config=read(HERE/'configurazione.json')
    parent=args.cadenza_da.resolve() if args.cadenza_da else None
    if parent:
        config['configurazioni']=['una_etichetta','due_etichette']
        origin=out/'origine.json'
        digest=sha256((parent/'conversazioni.json').read_bytes()).hexdigest()
        if origin.exists() and read(origin)['sha256']!=digest:
            parser.error('La conversazione di origine è diversa da quella salvata.')
        write(origin,{'sha256':digest})
    snapshot=out/'protocollo.json'
    if snapshot.exists() and read(snapshot)!=config:
        parser.error('La configurazione salvata è diversa.')
    write(snapshot,config)
    if args.verifica:
        audit(out,config,parent)
    else:
        await (score(out,config,args.valutatore,parent) if args.valuta else generate(out,config,parent))


if __name__=='__main__':
    asyncio.run(main())
