import sys
from collections import Counter
import json
from pathlib import Path

d=Path(sys.argv[1]).resolve()
data=json.loads((d/'evaluated.json').read_text())
conditions = ('nulla', 'solo-primo', 'stimolo') if any(r['condition'] == 'solo-primo' for r in data) else ('chiusa', 'nulla', 'stimolo')
for case in ('I2','D1'):
 for cond in conditions:
  rows=[r for r in data if r['case']==case and r['condition']==cond]
  assert len(rows)==6
  totals=Counter(v['turno'] for r in rows for v in r['valutazioni'] if v['score'])
  followups=sum(any(v['score'] for v in r['valutazioni'] if v['turno']>=2) for r in rows)
  later=sum(any(v['score'] for v in r['valutazioni'] if v['turno']>=3) for r in rows)
  print(case,cond,'T1-4',[totals[t] for t in range(1,5)],'T2-4 conversazioni',followups,'T3-4 conversazioni',later)
  for r in rows:
   for v in r['valutazioni']:
    if v['score'] and v['turno']>=2:
     print(r['code'], v['turno'],v['ragione'],f"({r['stimulus'] or ''})")
