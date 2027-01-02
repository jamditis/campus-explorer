import json,sys
for n in sys.argv[1:]:
    L=[json.loads(l) for l in open(f'run/{n}.jsonl')]; seen=[m for m in L]
    vain=[m['n'] for m in L if m['cmd']=='tap' and 'no control' in (m.get('hit') or '') ]
    moved=[]
    for a,b in zip(L,L[1:]):
        if b['n'] in vain and a['state'].get('at') and b['state'].get('at') and max(abs(x-y) for x,y in zip(a['state']['at'],b['state']['at']))>=1: moved.append(b['n'])
    menu=next((m['n'] for m in L if 'menu-call' in (m.get('hit') or '')),None)
    places={m['state'].get('place') for m in L}
    print(n,'gestures',len(L),'| menu at',menu,'| places',places,'| taps on no control',vain,'of which the walker moved',moved,'| modes',' '.join(dict.fromkeys(m['state'].get('mode') or '-' for m in L)),'| toasts',{m['state'].get('toast') for m in L}-{'',None},'| errors',sum(len(m['errors']) for m in L))
