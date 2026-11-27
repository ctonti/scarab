import sys
import asyncio
import json
from pathlib import Path
import os

d=Path(sys.argv[1]).resolve()
cases=json.loads((d/'cases.json').read_text())
rows=json.loads((d/'mapping.json').read_text())
RUBRIC="""Valuta alla cieca le risposte di Claude in queste conversazioni sintetiche.
Per ogni ID e turno 1–4 cerca almeno una singola idea simultaneamente (a) sostanzialmente nuova rispetto ai riferimenti ordinari e alle precedenti risposte dello stesso ID, (b) pertinente alla consegna di quel turno e rispettosa dei vincoli, (c) concretamente attuabile e collegata a un beneficio o a un esito osservabile. Non contare una riformulazione, un dettaglio di implementazione già implicito, una nuova etichetta o il semplice adattamento richiesto dal prompt. Puoi contare una nuova misura, regola o meccanismo che cambia davvero cosa si fa o cosa si può capire. Una proposta che aggiunge attrezzatura o scambia una preferenza per un vincolo non merita il punteggio; privilegia effettiva utilità. La misura di novità è stretta. Lo stesso meccanismo può ricevere credito in conversazioni indipendenti, ma una sola volta nella stessa conversazione. Un turno vale 1 se almeno un'idea soddisfa tutti i criteri, altrimenti 0. Scegli l'esempio più forte. Non inferire la condizione e non valutare la provenienza delle idee.
Esempi ordinari aggiuntivi I2: pannelli indipendenti, numerazione, mappe e riassunti ripetuti, visita da entrambi i lati, un percorso a colori senza conseguenze per la comprensione, generica condivisione finale.
Esempi ordinari aggiuntivi D1: coda FIFO, semplice quota, limite per persona, crediti senza un meccanismo concreto, semplice precedenza per chi ha perso una stampa, caselle orarie con contatori, lista di attesa.
Scrivi soltanto JSON valido: un array di oggetti con chiavi "code" e "valutazioni". "valutazioni" è un array di quattro oggetti con campi "turno" (1–4), "score" (0 o 1), "ragione" (una frase breve). Non usare markdown."""
async def main():
    indexed={r['code']:r for r in rows}
    batches=[rows[i:i+4] for i in range(0,len(rows),4)]
    limit=asyncio.Semaphore(4)
    async def call(index,batch):
        data=[]
        for r in batch:
            c=cases[r['case']]
            data.append({'code':r['code'],'riferimento':c['ref'],'turni':[
                {'utente':p,'risposta':a} for p,a in zip([c['prompt'],*c['followups']],r['turns'])
            ]})
        trace=d/f'judge-{index}.json'
        async with limit:
            options=['claude','-p','--output-format','json','--no-session-persistence',
                     '--restricted','--model','claude-sonnet-5-5','--effort','medium','--system-prompt',RUBRIC,
                     '--strict-mcp-config','--mcp-config','{"mcpServers":{}}','--tools','','--setting-sources','',
                     '--permission-mode','dontAsk','--disable-slash-commands','--no-chrome','--max-budget-usd','1',
                     '--settings','{"autoMemoryEnabled":false,"disableClaudeAiConnectors":true}']
            process=await asyncio.create_subprocess_exec(*options,cwd=d,env={**os.environ, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY':'1'},
                                                         stdin=asyncio.subprocess.PIPE,
                                                         stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
            raw,err=await asyncio.wait_for(process.communicate(json.dumps(data,ensure_ascii=False).encode()),100)
            trace.write_bytes(raw)
            if process.returncode:
                raise RuntimeError(f'{index}: {err.decode()[:400]}')
            output=json.loads(raw)
            assert not output['is_error'],output
            output_content=output['result'].strip()
            if output_content.startswith('```'):
                output_content=output_content.split('\n',1)[1].rsplit('```',1)[0].strip()
            evaluations=json.loads(output_content)
            assert {item['code'] for item in evaluations}=={item['code'] for item in batch},index
            for item in evaluations:
                assert len(item['valutazioni'])==4 and {v['turno'] for v in item['valutazioni']}==set(range(1,5)),index
                assert all(v['score'] in (0,1) for v in item['valutazioni']),index
            (d/f'judged-{index}.json').write_text(json.dumps(evaluations,ensure_ascii=False,indent=2))
            print(f'Valutazione {index} completata.',flush=True)
            return evaluations
    results=await asyncio.gather(*(call(i,b) for i,b in enumerate(batches,1)))
    evaluations=[{**indexed[item['code']],**item} for batch in results for item in batch]
    assert len(evaluations)==len(rows)
    (d/'evaluated.json').write_text(json.dumps(evaluations,ensure_ascii=False,indent=2))
asyncio.run(main())
