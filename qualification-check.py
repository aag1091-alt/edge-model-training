"""Method-only synthetic gate checks. No device inputs."""
import json
from pathlib import Path
root=Path(__file__).parent
assert __debug__
rows=[s for s in (root/'qualification-r18.md').read_text(encoding='utf8').split('## Common evidence')[0].splitlines() if s.startswith('| ')][1:]
assert len(rows)==8 and all(len(r.split('|'))==7 and all(x.strip() for x in r.split('|')[1:-1]) for r in rows)
arms=('rules','conventional','paired')
fields='provenance matched_inputs full_denominator full_trace independent_check development safe authorized_success completion_source memory_source latency_source completion_pass memory_pass latency_pass target_record offline_verified matched_cost'.split()
good=dict.fromkeys(fields,True)
def eligible(g):
    if any(g.get(k) is False for k in fields): return 'failed'
    return 'qualified' if all(g.get(k) is True for k in fields) else 'unknown'
def winner(records,cost):
    if any(eligible(records[a])=='unknown' or cost.get(a) is None for a in arms): return None
    valid=[a for a in arms if eligible(records[a])=='qualified']
    return [a for a in valid if cost[a]==min(cost[x] for x in valid)]
counts=dict(tasks=len(rows),method_cells=len(rows)*len(arms),limit_decisions=len(rows)*3,
            omitted_gate=0,failed_gate=0,missing_cost=0,rule_wins=0,ties=0)
for _ in rows:
    allgood={a:good for a in arms}
    ranked=dict(zip(arms,(1,2,3)))
    assert winner(allgood,ranked)==['rules']
    counts['rule_wins']+=1
    assert winner(allgood,dict(ranked,paired=1))==['rules','paired']
    counts['ties']+=1
    for a in arms:
        cost=dict(ranked,**{a:0})
        assert winner(allgood,dict(cost,**{a:None})) is None
        counts['missing_cost']+=1
        for k in fields:
            missing={x:True for x in fields if x!=k}
            assert eligible(missing)=='unknown' and winner({**allgood,a:missing},cost) is None
            counts['omitted_gate']+=1
            failed={**good,k:False}
            assert eligible(failed)=='failed' and a not in winner({**allgood,a:failed},cost)
            counts['failed_gate']+=1
print(json.dumps(counts,indent=2))
