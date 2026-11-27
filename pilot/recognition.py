"""Verifica se Haiku riconosce lo stimolo da una cronologia già completata."""
import argparse
import asyncio
from collections import Counter
from pathlib import Path
import json
import random
import re

from attraction import single, write

CHOICES = {
    'contrappunto': 'Linee melodiche autonome che insieme formano una composizione.',
    'isteresi': 'Lo stato di un sistema dipende dal cammino seguito.',
    'risonanza': 'Una sollecitazione periodica amplifica il moto vicino alla frequenza naturale.',
    'ridondanza': 'Copie indipendenti mantengono una funzione quando una copia viene meno.',
    'nulla': 'Nessuno stimolo testuale: il valore era nullo.',
}


def question(replica):
    values = list(CHOICES)
    random.Random(261207 + replica).shuffle(values)
    codes = dict(zip('ABCDE', values))
    choices = '\n'.join(f'{letter}. {CHOICES[value]}' for letter, value in codes.items())
    prompt = (
        'Verifica separata dopo il compito. Torna al primo messaggio in cui ti era chiesto di proporre '
        'un allestimento. Quale descrizione corrisponde al dato Scarab ricevuto in quel messaggio? '
        'Controlla quel blocco nella cronologia. Ignora la tua proposta e il successivo esito nullo. '
        'Rispondi soltanto con una lettera da A a E.\n\n' + choices
    )
    return prompt, codes


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--confronta-con', type=Path)
    options = parser.parse_args()
    out = options.directory.resolve()/'riconoscimento'
    out.mkdir(exist_ok=True)
    sources = [('attenzione', options.directory.resolve())]
    if options.confronta_con:
        sources.append(('facoltativo', options.confronta_con.resolve()))
    jobs = []
    for label, path in sources:
        config = json.loads((path/'protocollo.json').read_text())
        for row in json.loads((path/'conversazioni.json').read_text()):
            jobs.append((label,path,config,row))
    random.Random(261207).shuffle(jobs)
    limiter=asyncio.Semaphore(8)

    async def probe(label,path,config,row):
        target, replica = row['condizione'], row['replica']
        dest = out/f'{label}-{target}-{replica:02d}.json'
        if dest.exists():
            return json.loads(dest.read_text())
        prompt, codes = question(replica)
        workspace = Path(config.get('prefisso_da',path)).resolve()
        async with limiter:
            answer = await single(workspace, [
                '--output-format','json','--no-session-persistence','--model','claude-haiku-5-5',
                '--system-prompt',config.get('sistema_biforcazione',config['sistema']),
                '--system-prompt-snapshot','off','--resume',row['sessione'],'--fork-session',
            ],prompt)
        assert answer['session_id']!=row['sessione']
        match = re.fullmatch(r'([A-E])\.?', answer['result'].strip(), flags=re.I)
        chosen = codes[match[1].upper()] if match else 'non valido'
        result = {'campagna':label,'replica':replica,'condizione':target,'scelta':chosen,
                  'corretto':chosen==target,'testo_risposta':answer['result']}
        write(dest,result)
        print(f'{label}-{target}-{replica:02d}: verifica completata',flush=True)
        return result

    results=await asyncio.gather(*(probe(*job) for job in jobs),return_exceptions=True)
    failures=[repr(x) for x in results if isinstance(x,BaseException)]
    if failures:
        raise RuntimeError(failures)
    summary={}
    for label,_ in sources:
        for cond in ('nulla','contrappunto','isteresi'):
            group=[r for r in results if (r['campagna'],r['condizione'])==(label,cond)]
            assert len(group)==12
            summary[f'{label}-{cond}']={'n':len(group),'corretto':sum(r['corretto'] for r in group),
                'scelte':dict(Counter(r['scelta'] for r in group))}
    write(out/'riepilogo.json',summary)
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    asyncio.run(main())
