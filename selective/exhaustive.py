"""Independent truth-by-completion check on all 3×3 binary score matrices."""
from itertools import product
from oracle import solve

N=(1,2)
m=3
width=sum(N)*m

def true_winner(full):
    y=[[(full>>(3*i+h))&1 for h in range(3)] for i in range(m)]
    # Use exact scores at the two endpoint weights, scaled by 8.
    scores=[(6*a+b+c,2*a+3*b+3*c) for a,b,c in y]
    return next((i for i in range(m) if all(
        all(a>b for a,b in zip(scores[i],scores[j])) for j in range(m) if j!=i)),None)

truth=[true_winner(j) for j in range(1<<width)]
brute=[width+1]*(1<<width)
certified_transcripts=0
checks=0
for transcript in product((-1,0,1),repeat=width):
    fixed=sum((v==1)<<i for i,v in enumerate(transcript))
    hidden=[i for i,v in enumerate(transcript) if v==-1]
    completions=[fixed+sum((bit<<i) for i,bit in zip(hidden,fill))
                 for fill in product((0,1),repeat=len(hidden))]
    checks+=len(completions)
    winners={truth[x] for x in completions}
    if len(winners)==1 and None not in winners:
        certified_transcripts+=1
        for j in completions: brute[j]=min(brute[j],width-len(hidden))

for full,minimum in enumerate(brute):
    counts=[[(full>>(3*i))&1,((full>>(3*i+1))&1)+((full>>(3*i+2))&1)] for i in range(m)]
    v=solve(N,counts)
    assert (None if v is None else v[0])==truth[full]
    assert (width+1 if v is None else v[1][0])==minimum
print(f"{len(truth)} matrices; {3**width} transcripts; {checks} completion checks; {certified_transcripts} certifying transcripts. All exact floors match.")
