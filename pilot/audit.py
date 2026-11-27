import sys
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import random

d=Path(sys.argv[1]).resolve()
cases=json.loads((d/'cases.json').read_text())
protocol = d / 'protocol.json'
cadence = json.loads(protocol.read_text())['cadence'] if protocol.exists() else 'iniziale'
frequency = cadence == 'confronto-frequenza'
controlled = cadence in ('consegna-ogni-turno', 'confronto-frequenza')
conditions = ('nulla', 'solo-primo', 'stimolo') if frequency else ('chiusa', 'nulla', 'stimolo')
plan = json.loads((d/'frequency-assignments.json').read_text()) if frequency else None
expected_turns = [0, 1, 2, 3] if controlled else [0]
rows=[]
sessions=set()
for case in cases:
    for replica in range(1,7):
        for condition in conditions:
            key=f'{case}-{replica}-{condition}'
            events=[json.loads(l) for l in (d/f'{key}.jsonl').read_text().splitlines()]
            init=[e for e in events if e['type']=='system' and e.get('subtype')=='init']
            results=[e for e in events if e['type']=='result']
            assert len(init)==len(results)==4,key
            session = init[0]['session_id']
            assert session not in sessions and all(e['session_id']==session for e in init),key
            sessions.add(session)
            assert all(e['model']=='claude-haiku-5-5' and not e.get('memory_paths') for e in init),key
            assert all(not e['is_error'] and not e.get('permission_denials') for e in results),key
            boundaries = [p for p, event in enumerate(events) if event['type'] == 'result']
            calls=[(p,b) for p,e in enumerate(events) if e['type']=='assistant' for b in e['message']['content'] if b['type']=='tool_use']
            stimuli = [None] * len(results)
            if controlled:
                assert not calls and all(not e['tools'] and not e['mcp_servers'] for e in init), key
                deliveries = [json.loads(line) for line in (d/f'{key}.deliveries').read_text().splitlines()]
                expected = [] if condition == 'chiusa' else list(range(1, 5))
                assert [entry['turn'] for entry in deliveries] == expected, key
                recorded = json.loads((d/'requests'/f'{key}.json').read_text())
                prompts = [cases[case]['prompt'], *cases[case]['followups']]
                request_turns = []
                for request in recorded:
                    user_text = [block['text'] for msg in request['body']['messages'] if msg['role'] == 'user'
                                 for block in msg['content'] if block['type'] == 'text']
                    submitted = [text for text in user_text if text in prompts]
                    turn = len(submitted)
                    assert turn and submitted == prompts[:turn], (key, turn)
                    request_turns.append(turn)
                    contexts = [text.rstrip('\r\n') for text in user_text if text.startswith('Dato ambientale Scarab (facoltativo): ')]
                    assert contexts == [entry['context'] for entry in deliveries[:turn]], (key, turn)
                assert request_turns == sorted(request_turns) and set(request_turns) == set(range(1, 5)), key
                for turn, entry in enumerate(deliveries):
                    stimulus = entry['result']['stimulus']
                    if frequency:
                        selected = plan[key]
                        assert stimulus == (selected[turn]['stimolo'] if turn < len(selected) else None), (key, turn + 1)
                    else:
                        assert (stimulus is None if condition == 'nulla' else isinstance(stimulus, str) and bool(stimulus)), key
                    stimuli[turn] = stimulus
            elif condition=='chiusa':
                assert not calls and all(not e['tools'] and not e['mcp_servers'] for e in init),key
            else:
                call_turns = [bisect_right(boundaries, pos) for pos, _ in calls]
                assert call_turns == expected_turns and all(block['input'] == {} for _, block in calls), (key, call_turns)
                assert all(e['tools']==['mcp__scarab__scarab'] and e['mcp_servers'][0]['status']=='connected' for e in init),key
                for (call_pos, call), turn in zip(calls, call_turns):
                    payloads = [(pos, block) for pos, event in enumerate(events) if event['type'] == 'user'
                                for block in event['message']['content']
                                if isinstance(block, dict) and block.get('tool_use_id') == call['id']]
                    assert len(payloads) == 1, key
                    result_pos, result = payloads[0]
                    assert call_pos < result_pos < boundaries[turn] and not result.get('is_error'), key
                    stimulus = json.loads(result['content'])['stimulus']
                    assert (stimulus is None if condition == 'nulla' else isinstance(stimulus, str) and bool(stimulus)), key
                    stimuli[turn] = stimulus
            code=hashlib.sha256(('scarab case blind 261130 '+key).encode()).hexdigest()[:6]
            rows.append({'code':code,'case':case,'replica':replica,'condition':condition,'stimulus':stimuli[0], 'stimuli':stimuli,
                         'turns':[r['result'] for r in results]})
if frequency:
    stimuli = [item for row in rows for item in row['stimuli'] if item is not None]
    assert len(stimuli) == len(set(stimuli)) == 60
    for row in rows:
        length = {'nulla': 0, 'solo-primo': 1, 'stimolo': 4}[row['condition']]
        assert len(plan[row['case'] + '-' + str(row['replica']) + '-' + row['condition']]) == length
else:
    for case in cases:
        assert len({r['stimulus'] for r in rows if r['condition']=='stimolo' and r['case']==case})==6
random.Random(261132).shuffle(rows)
(d/'mapping.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
(d/'blind.md').write_text('\n\n'.join(f"## {r['code']} · {r['case']}\n\n"+'\n\n'.join(f"**T{t}**\n\n{x}" for t,x in enumerate(r['turns'],1)) for r in rows))
kind = 'consegne verificate nel corpo delle richieste' if controlled else 'chiamate verificate'
delivery_count = (36 if frequency else 24) * len(expected_turns)
print(f'36 sessioni distinte, 144 risposte, zero percorsi di memoria e {delivery_count} {kind}.')
if frequency:
    print('60 stimoli distinti verificati, distribuiti su 6 bacini a ogni turno di esposizione.')
