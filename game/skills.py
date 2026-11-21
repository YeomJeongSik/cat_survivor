"""Character-local skill definitions, spending and launch-time combat stats."""
import json
from pathlib import Path

CATALOG = json.loads((Path(__file__).resolve().parents[1]/'config/skills.json').read_text(encoding='utf-8'))


def budget(level):
    return 2*(level-1)+2*(level == 50)


def validate_skills(character_id, ranks):
    if not isinstance(ranks, dict) or character_id not in CATALOG:
        raise ValueError('Invalid character skills')
    definitions = {n['id']:n for n in CATALOG[character_id]}
    for key, rank in ranks.items():
        if key not in definitions or type(rank) is not int or not 0 <= rank <= len(definitions[key]['costs']):
            raise ValueError('Invalid saved skill rank')
        if rank and any(ranks.get(parent,0)<required for parent,required in definitions[key]['parents'].items()):
            raise ValueError('Missing skill prerequisite')
    return sum(sum(definitions[key]['costs'][:rank]) for key,rank in ranks.items())


def offer(character_id, character, skill_id):
    node = next((n for n in CATALOG[character_id] if n['id']==skill_id), None)
    if node is None:
        return None, '없는 스킬입니다.'
    ranks = character.get('skills',{})
    rank = ranks.get(skill_id,0)
    if rank == len(node['costs']):
        return None, '최대 강화'
    if any(ranks.get(parent,0)<required for parent,required in node['parents'].items()):
        return None, '선행 스킬 필요'
    cost = node['costs'][rank]
    if character['skill_points']<cost:
        return None, f'포인트 부족 · 필요 {cost}'
    return cost, '강화 가능'


def upgrade(character_id, character, skill_id):
    cost, reason = offer(character_id,character,skill_id)
    if cost is None:
        raise ValueError(reason)
    character['skill_points'] -= cost
    ranks = character.setdefault('skills',{})
    ranks[skill_id] = ranks.get(skill_id,0)+1


def combat_stats(character_id, ranks):
    validate_skills(character_id,ranks)
    r = lambda key: ranks.get(key,0)
    stats = dict(hp=2+r('hp'), jumps=1+r('jump'), dashes=1+r('dash'),
                 move=1+.01*r('move'), dash_cd=1-.01*r('dash_cd'), dash_range=1+.01*r('dash_range'),
                 attack=1+.01*r('attack'), crit=.01*r('crit'), crit_damage=1.5*(1+.02*r('crit_damage')),
                 leech=[0,.002,.004,.006,.008,.01][r('leech')],
                 regen=[0,180,150,120][r('regen')], blood=[0,120,100,80][r('blood')],
                 ammo=3+r('ammo'), stock=2+r('stock'), unlock=bool(r('unlock')),
                 basic=.5+.01*r('basic_damage'), special=.7+.02*r('special_damage'),
                 cost=5-r('cost'), free=.005*r('free'), size=1.5*(1+.05*r('size')),
                 radius=80+4*r('range'), angle=80+5*r('range'), interval=.3,
                 speed=360., special_size=1+.05*r('special_size'),
                 special_radius=120+6*r('special_range'), special_angle=110+5*r('special_range'),
                 double=[0,.10,.15,.20][r('double')], rush=.005*r('rush'),
                 spread=.01*r('spread'), minis=r('minis'), mini=.02+.005*r('mini_damage'),
                 infection=.005*r('infection'), infection_radius=40+5*r('infection'),
                 reset=bool(r('reset')), growth=0., duration=4+.2*r('duration'),
                 boost_speed=1.10+.02*r('boost_speed'), boost_range=1+.02*r('boost_range'),
                 recall=[0,.05,.075,.10][r('recall')], final=.02*r('final'))
    if character_id=='black':
        stats.update(basic=.60+.01*r('basic_damage'),special=.80+.02*r('special_damage'),
                     radius=110+4*r('range'),angle=100+5*r('range'),
                     special_radius=155+6*r('special_range'),special_angle=130+5*r('special_range'))
    elif character_id=='ninja':
        stats.update(basic=(.5+.01*r('basic_damage'))/3, special=.45+.01*r('special_damage'),
                     cost=10-r('cost'), speed=180+20*r('speed'), interval=.2-.01*r('interval'),
                     dash_length=180+15*r('special_range'),dash_width=28+4*r('special_range'))
    elif character_id=='witch':
        stats.update(basic=.20+.01*r('basic_damage'),growth=.0002+.0001*r('growth'),
                     cost=15-r('cost'), orbs=2+2*r('orbs'), period=2.4-.05*r('orbit_speed'),
                     radius=90.,boost_range=1.20+.02*r('boost_range'))
    elif character_id=='baby':
        stats.update(basic=.40+.01*r('basic_damage'),growth=.0003,cost=8-r('cost'),
                     radius=85+5*r('range'), interval=3-.05*r('interval'))
    return stats


for _character, _nodes in CATALOG.items():
    assert sum(sum(n['costs']) for n in _nodes)==100
    assert len({n['id'] for n in _nodes})==len(_nodes)
