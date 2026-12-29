"""Generate an offline figure from measured results in the working directory."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

atlas, clarity = (json.loads(Path(f'{name}.json').read_text())['runs']
                  for name in ('atlas','clarity'))
fig,(a,b) = plt.subplots(1,2,figsize=(10,4),layout='constrained')
fig.suptitle('Offline pilots   /   Recorded inputs, generated evaluation splits',weight='bold')
for ax in (a,b):
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.2)
for i,method in enumerate(['dijkstra','astar','alt','learned']):
    vals = [np.mean([p[method]['expanded'] for p in run['pairs']]) for run in atlas]
    a.bar(i,np.mean(vals),color='#147876')
    a.scatter([i]*3,vals,color='#152a45')
a.set_xticks(range(4),['Dijkstra','A*','ALT','MLP tie'])
a.set_title('C01  /  Mean expansions per seed')
for key,label,color in [('correct','Logistic','#147876'),('majority_correct','Majority','#b85125')]:
    b.scatter([r['task'] for r in clarity],[r[key]/r['n'] for r in clarity],label=label,color=color)
b.set_xticks(range(1,6),[f'LP{i}' for i in range(1,6)])
b.set_ylim(0,1)
b.set_title('C20  /  Holdout accuracy by task')
b.legend(loc='lower left',ncol=2,frameon=False)
plt.rcParams['svg.fonttype']='none'
fig.savefig('results.svg')
svg = Path('results.svg')
svg.write_text(''.join(line.rstrip()+'\n' for line in svg.read_text().splitlines()))
