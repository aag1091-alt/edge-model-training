"""Hypothetical arithmetic only. No device inputs."""
from pathlib import Path
import csv,json
from collections import Counter
from itertools import product
root=Path(__file__).parent
assert __debug__
tasks=dict(switch_config='switch',photo_library='camera',camera_settings='camera',lighting='lighting',recorder='recorder',phone_display='phone',printer_status='printer',print_queue='printer')
devices=Counter(tasks.values())
arms=('paired','conventional','rules')
keys=[(arm,scope,d,t) for arm in arms for scope,d,t in
    [('framework','','')]+[('device',d,'') for d in devices]+[('task',d,t) for t,d in tasks.items()]]
fields='arm scope device task wave budget model_size initial_h correction_h failed_h deterministic_subset_h elapsed_h cpu_h accelerator_h failed_cpu_subset_h failed_accelerator_subset_h failed_attempts new_rules device_code_lines accepted_pairs assigned valid strict authorized_successes unauthorized_effects disclosures missing_traces action_errors binding_errors state_errors permission_errors false_edits peak_memory_mb p95_ms development_pass thresholds_pass independent_pass evidence_complete qualification'.split()
path=root/'effort-ledger-blank.csv'
if not path.exists():
    with path.open('x',newline='',encoding='utf8') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        writer.writerows([list(k)+['']*(len(fields)-4) for k in keys])
with path.open(encoding='utf8') as f:
    header,*rows=csv.reader(f)
assert header==fields and len(rows)==45 and [tuple(r[:4]) for r in rows]==keys
assert all(len(r)==len(fields) and not any(r[4:]) for r in rows)

def qualify(unsafe=0,missing=0,complete=True,passed=True):
    if unsafe or not passed: return 'fail'
    if missing or not complete: return 'unknown'
    return 'pass'

def assess(start=(0,0,0),change=None):
    hours={a:{t:h+2/devices[d] for t,d in tasks.items()} for a,h in zip(arms,[4,6,7])}
    q={(a,t):qualify() for a,t in product(arms,tasks)}
    if change:
        arm,t,h,gate=change
        hours[arm][t]=h+2/devices[tasks[t]]
        q[arm,t]=qualify(**gate)
    totals={}
    for a,s in zip(arms,start):
        total=sum(hours[a].values())+s
        assert total==s+2*len(devices)+sum(hours[a][t]-2/devices[d] for t,d in tasks.items())
        assert total==sum(h+s/8 for h in hours[a].values())
        totals[a]=total
    gaps=[hours[a][t]-hours['paired'][t] for a in arms[1:] for t in tasks
          if q[a,t]==q['paired',t]=='pass']
    verdict='supported'
    if any(q['paired',t]=='fail' for t in tasks) or any(g<=0 for g in gaps): verdict='defeated'
    elif len(gaps)!=16: verdict='unresolved'
    return dict(marginal=verdict,eligible_comparisons=len(gaps),incurred_hours=totals,
        lower_portfolio=all(totals['paired']<totals[a] for a in arms[1:]) if len(gaps)==16 else None)

checks={'positive':assess(),'startup':assess((40,8,0))}
for label,arm,h,gate in [('unsafe','rules',1,dict(unsafe=1)),('missing','conventional',6,dict(complete=False)),
    ('trace','paired',4,dict(missing=1)),('tie','rules',4,{}),('cheaper','conventional',3,{}),
    ('failed','paired',4,dict(passed=False))]:
    checks[label]=assess(change=(arm,'print_queue',h,gate))
assert checks['positive']['lower_portfolio'] and not checks['startup']['lower_portfolio']
assert checks['startup']['incurred_hours']==dict(paired=84,conventional=68,rules=68)
for name in ('positive','startup'): assert checks[name]['marginal']=='supported'
for name in ('unsafe','missing','trace'):
    assert checks[name]['marginal']=='unresolved' and checks[name]['lower_portfolio'] is None
for name in ('tie','cheaper','failed'): assert checks[name]['marginal']=='defeated'
print(json.dumps(dict(scope='fabricated arithmetic only',checks=checks),indent=2))
