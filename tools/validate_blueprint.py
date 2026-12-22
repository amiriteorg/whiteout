"""Structural checks only: no game runtime or narrative quality claims."""
import json, tomllib
from pathlib import Path
P = Path(__file__).resolve().parents[1]
agents = list((P/'.codex'/'agents').glob('*.toml'))
assert len(agents) == 8
names = set()
for p in agents:
    a = tomllib.loads(p.read_text())
    assert all(isinstance(a.get(k),str) and a[k].strip() for k in ('name','description','developer_instructions')), p
    assert a['name'] not in names and p.stem == a['name'], p
    names.add(a['name'])
tomllib.loads((P/'.codex'/'config.toml').read_text())
case = json.loads((P/'content'/'cases'/'silent-relay.json').read_text())
facts = {f['id']:f for f in case['facts']}
assert len(facts)==len(case['facts'])
assert case['players']==[3,4]
stages = case['stages']
assert len({s['id'] for s in stages})==len(stages)
all_outputs = set(case['initial'])
for s in stages:
    assert not all_outputs.intersection(s['unlocks']), (s['id'], 'duplicate output')
    all_outputs.update(s['unlocks'])
assert set(facts)<=all_outputs
for s in stages: assert set(s['requires_all'])<=all_outputs
def reachable(blocked=frozenset()):
    state=set(case['initial']); seen=set()
    while True:
        candidates=[s for s in stages if s['id'] not in seen and set(s['requires_all'])<=state]
        if not candidates: break
        for s in candidates:
            seen.add(s['id']); state.update(set(s['unlocks'])-blocked)
    return state,seen
state,seen=reachable()
assert len(seen)==len(stages), 'cyclic or unreachable stage'
assert len(state.intersection(facts))==len(facts)
r=case['resolution']
assert r['culprit'] in case['suspects']
assert set(r['requires'])<=state
for group in r['evidence_any_by_group']:
    assert len(set(group))>=2 and set(group)<=facts.keys()
    assert len({facts[f]['essential_group'] for f in group})==1
for fact in facts.values():
    if 'duplicate_of' in fact:
        other=facts[fact['duplicate_of']]
        assert other['essential_group']==fact['essential_group']
for fact in facts:
    state,_=reachable({fact})
    assert all(state.intersection(group) for group in r['evidence_any_by_group']), ('single-fact loss',fact)
print(f'PASS: {len(agents)} agent TOML files, project config, {len(stages)} reachable stages, {len(facts)} unique facts, {len(r["evidence_any_by_group"])} redundant evidence groups; each single-fact loss remains structurally solvable.')
print('NOT TESTED: Godot runtime, actual clue logic/fairness, device performance, networking, disconnect, scene geometry.')
