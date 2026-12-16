"""Original geometric specimens. No manuscript artwork."""
from . import PROFILE,CP

def scalars(s):
    ids={c:PROFILE['ranges'][0][0]+i for i,c in enumerate('ABCDEFGHIJ')}
    return ''.join(chr(CP.get(k) or ids.get(k) or int(k,16)) for k in s.split())

def sample(extra=0):
    a,critical,num=[r[0] for r in PROFILE['ranges']]
    codes=list(range(a,a+10))+[int(k,16) for k in
        '156BF 15681 156BD 156BC 155DE 15569 15559 15674 15561 15671 155FF 15532 156CD 1562A'.split()]
    codes+=list(range(critical,critical+4))+list(range(num,num+20))
    codes+= [c for c in range(a,PROFILE['ranges'][0][1]+1) if c not in codes][:extra]
    def shape(i,name):
        t=.19+(i%5)*.045
        paths=[[(0,0),(0,1),(t,1),(t,.2),(1,.2),(1,0)],
               [(.44,.73),(.56,.73),(.56,.96-i%3*.06)],
               [(.69,.36),(.69,.47+i%4*.08),(.98,.36)]]
        if name in ('A','u15674'):
            paths=[[(0,0),(0,1),(.8,1),(.8,.84),(.15,.84),(.15,.15),(1,.15),(1,0)]]
        if name.startswith('lig'):
            paths=[[(0,1),(1,1),(.4,.5),(1,0),(0,0),(.26,.5)]]
        return dict(id=name,glyph=name,weights=[1,3] if name=='J' else [3,3],
                    anchor=[.2,.3],size=[[6,4],[4,6],[6,6]][i%3],paths=paths)
    signs=[dict(shape(i,chr(65+i) if i<10 else f'u{c:X}'),cp=c) for i,c in enumerate(codes)]
    return dict(version=1,profile=PROFILE['revision'],provenance='MOT synthetic test shapes',
                signs=signs,insertions={k:[.22,.22,.54,.54] for k in ('A/B','A/ligBC','u15674/u15561')},
                ligatures={k:shape(0,v) for k,v in [('A/B','ligAB'),('B/C','ligBC'),('u15671/u155FF','ligPQ')]})
