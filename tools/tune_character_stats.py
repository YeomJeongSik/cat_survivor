"""Compare temporary stat-only candidates before changing production values."""
import json
from pathlib import Path
import statistics
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import game.combat as combat
from tools.measure_balance import combat_run,snapshot

CANDIDATES={
    'witch':[
        dict(name='current'),
        dict(name='four_orbs_ten_cap',orbs=4,step=1,cap=10,damage=.18,growth=.00015,growth_step=.00005),
        dict(name='four_orbs_eight_cap',orbs=4,step=1,cap=8,damage=.2,growth=.0002,growth_step=.00005),
        dict(name='three_orbs_sturdy',orbs=3,step=1,cap=9,damage=.2,growth=.0002,growth_step=.00005,hp=1),
        dict(name='four_orbs_sturdy',orbs=4,step=1,cap=10,damage=.18,growth=.00015,growth_step=.00005,hp=1)],
    'baby':[
        dict(name='current'),dict(name='sturdy',hp=1),
        dict(name='sturdy_quicker',hp=1,interval=1.75,radius=125),
        dict(name='quick_wide',interval=1.5,radius=135),
        dict(name='sturdy_wide',hp=1,interval=1.75,radius=130)]}


def stats_for(original,cid,ranks,candidate):
    stats=original(cid,ranks)
    stats['hp']+=candidate.get('hp',0)
    if cid=='witch' and 'orbs' in candidate:
        stats.update(orbs=candidate['orbs']+candidate['step']*ranks.get('orbs',0),
                     basic=candidate['damage']+.01*ranks.get('basic_damage',0),
                     growth=candidate['growth']+candidate['growth_step']*ranks.get('growth',0))
    elif cid=='baby':
        if 'interval' in candidate:
            stats['interval']=candidate['interval']-.05*ranks.get('interval',0)
            stats['basic_cooldown']=stats['interval']
        if 'radius' in candidate:stats['radius']=candidate['radius']+5*ranks.get('range',0)
    return stats


def main():
    out=ROOT/'output/balance_v2'
    out.mkdir(parents=True,exist_ok=True)
    result=dict(hashes=snapshot(),conditions='In-memory stat-only candidates; real damage/cooldowns/AI, same mixed builds; fixed training seeds 17/41/73; no production saves',candidates=[])
    original=combat.combat_stats
    for cid,candidates in CANDIDATES.items():
        for candidate in candidates:
            def stats(character_id,ranks):
                return stats_for(original,character_id,ranks,candidate) if character_id==cid else original(character_id,ranks)
            with patch.object(combat,'combat_stats',side_effect=stats),patch.dict(combat.COMBAT,{'witch_max_orbs':candidate.get('cap',combat.COMBAT['witch_max_orbs'])}):
                runs=[combat_run(cid,level,seconds=1200,seed=seed) for level in (1,50) for seed in (17,41,73)]
            row=dict(character=cid,settings=candidate,runs=runs)
            result['candidates'].append(row)
            (out/'candidates.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
            print(cid,candidate['name'],[(level,round(statistics.median(x['elapsed'] for x in runs if x['level']==level),1)) for level in (1,50)],flush=True)
    result['completed']=True
    (out/'candidates.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':main()
