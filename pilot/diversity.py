"""Cluster the main solution mechanisms across blinded answers for each case and turn."""
import argparse
import asyncio
from itertools import combinations
import json
import os
from pathlib import Path
import random
import re

RUBRIC = """Raggruppa le risposte anonime per meccanismo della proposta principale.
Ogni insieme contiene risposte allo stesso compito e turno. Il testo può richiamare una proposta precedente: usa quello che è descritto nella risposta corrente. Se sono offerte più proposte distinte, considera quella raccomandata esplicitamente o, in assenza di preferenza, la prima proposta completa.
Due risposte appartengono alla stessa famiglia quando il cambiamento principale che propongono opera con lo stesso meccanismo. Ignora sinonimi, nomi, metafore, citazioni, colori, numeri o soglie che cambiano senza cambiare la soluzione. Se la struttura operativa cambia l'esperienza del visitatore, la regola di assegnazione o il modo di verificare, valuta se serve una famiglia distinta. Una parafrasi dello stimolo o un'etichetta suggestiva non bastano. Per un turno che chiede un test o un criterio di decisione, considera il meccanismo principale che viene realmente messo alla prova e il tipo di evidenza, evitando di separare famiglie per soglie numeriche simili.
Nel caso della mostra, due mezze storie che si completano al ricongiungimento possono rientrare nella stessa famiglia anche se una usa colori e una domande. Una tesi interamente autosufficiente per pannello può essere un meccanismo diverso. Nel caso della stampante, recuperare il tempo residuo dopo un guasto e riservare una finestra lunga con rotazione possono essere meccanismi diversi, quando sono il cambiamento principale.
Non valutare qualità, fattibilità, originalità assoluta o provenienza dello stimolo. Non inferire né nominare condizioni sperimentali. Ogni codice deve apparire una sola volta, il nome di ogni famiglia deve essere distinto e descrittivo. Evita una famiglia generica 'altro' quando le soluzioni sono diverse.
Restituisci soltanto JSON valido, un array di oggetti con campi: 'famiglia' (nome corto), 'meccanismo' (una frase operativa), 'codici' (array di identificatori). Niente testo fuori dal JSON."""


def clean_json(text):
    return json.loads(re.sub(r'^\s*```(?:json)?\s*(.*?)\s*```\s*$', r'\1', text.strip(), flags=re.S))


async def cluster(out, case, turn, user_prompt, cases):
    result_file = out / f'famiglie-{case}-T{turn}.json'
    if result_file.exists():
        groups = json.loads(result_file.read_text())
    else:
        payload = json.dumps({'caso': case, 'turno': turn, 'messaggio': user_prompt, 'risposte': cases}, ensure_ascii=False)
        process = await asyncio.create_subprocess_exec(
            'claude', '-p', '--output-format', 'json', '--no-session-persistence', '--restricted',
            '--model', 'claude-sonnet-5-5', '--effort', 'medium', '--system-prompt', RUBRIC,
            '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}', '--tools', '',
            '--setting-sources', '', '--permission-mode', 'dontAsk', '--disable-slash-commands',
            '--no-chrome', '--max-budget-usd', '1',
            '--settings', '{"autoMemoryEnabled":false,"disableClaudeAiConnectors":true}',
            cwd=out, env={**os.environ, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'},
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(payload.encode()), 120)
        except (TimeoutError, asyncio.CancelledError):
            process.kill()
            await process.wait()
            raise
        (out / f'valutatore-{case}-T{turn}.json').write_bytes(stdout)
        if process.returncode:
            raise RuntimeError(f'{case} T{turn}: {stderr.decode()[:500]}')
        answer = json.loads(stdout)
        if answer.get('is_error'):
            raise RuntimeError(f'{case} T{turn}: {answer.get("result", "")[:500]}')
        groups = clean_json(answer['result'])
    codes = [code for family in groups for code in family['codici']]
    assert sorted(codes) == sorted(c['codice'] for c in cases), (case, turn, 'codici mancanti o ripetuti')
    names = [family['famiglia'] for family in groups]
    assert len(names) == len(set(names)), (case, turn, 'nomi di famiglia ripetuti')
    result_file.write_text(json.dumps(groups, ensure_ascii=False, indent=2))
    print(f'{case}, turno {turn}: {len(groups)} famiglie complessive', flush=True)
    return groups


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('facoltativo', type=Path)
    parser.add_argument('obbligatorio', type=Path)
    options = parser.parse_args()
    base = options.facoltativo.resolve()
    latest = options.obbligatorio.resolve()
    out = latest / 'diversita'
    out.mkdir(exist_ok=True)
    cases = json.loads((latest/'cases.json').read_text())
    assert json.loads((base/'cases.json').read_text()) == cases
    old, new = (json.loads((path/'mapping.json').read_text()) for path in (base, latest))
    key = lambda row: (row['case'],row['replica'],row['condition'])
    assert {key(row):row['stimuli'] for row in old} == {key(row):row['stimuli'] for row in new}
    rows = [(mode, row) for mode, source in [('facoltativo',old),('obbligatorio',new)] for row in source]
    metadata, jobs = {}, []
    row_codes = list(range(101, 101 + len(rows)))
    random.Random(261203).shuffle(row_codes)
    for (mode,row),code in zip(rows,row_codes):
        metadata[str(code)] = {'istruzione':mode, 'caso':row['case'], 'replica':row['replica'],
                               'condizione':row['condition'], 'stimoli':row['stimuli'], 'risposte':row['turns']}
    for case, commands in cases.items():
        for i, prompt in enumerate([commands['prompt'],*commands['followups']],1):
            data = [{'codice':code, 'risposta':entry['risposte'][i-1]} for code,entry in metadata.items() if entry['caso']==case]
            random.Random(261203 + i).shuffle(data)
            jobs.append((case,i,prompt,data))
    limiter = asyncio.Semaphore(4)
    async def limited(job):
        async with limiter:
            return await cluster(out,*job)
    results = await asyncio.gather(*(limited(job) for job in jobs),return_exceptions=True)
    failures = [str(r) for r in results if isinstance(r,BaseException)]
    if failures:
        raise RuntimeError('\n'.join(failures))
    metrics = []
    for (case,turn,_,_),groups in zip(jobs,results):
        mapping = {code: family['famiglia'] for family in groups for code in family['codici']}
        for mode in ('facoltativo','obbligatorio'):
            for condition in ('nulla','solo-primo','stimolo'):
                family_names = [mapping[code] for code,r in metadata.items()
                                if (r['caso'],r['istruzione'],r['condizione'])==(case,mode,condition)]
                assert len(family_names)==6
                counts = {family: family_names.count(family) for family in set(family_names)}
                metrics.append({'caso':case,'turno':turn,'istruzione':mode,'condizione':condition,
                                'famiglie':len(counts),'dominante':max(counts.values()),
                                'coppie_distinte':sum(a!=b for a,b in combinations(family_names,2)),
                                'distribuzione':dict(sorted(counts.items()))})
    (out/'riepilogo.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
    (out/'codici.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
    print(f'{len(metrics)} confronti da {len(rows)} conversazioni.')


if __name__ == '__main__':
    asyncio.run(main())
