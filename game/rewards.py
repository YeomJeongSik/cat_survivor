"""Run settlement math, independent of rendering and disk writes."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_FLOOR
import json
import math
import copy
from pathlib import Path
from .skills import budget, validate_skills

RULES=json.loads((Path(__file__).resolve().parents[1]/'config/rewards.json').read_text(encoding='utf-8'))


def level_cost(level):
    return RULES['level_exp_base']+(level-1)*RULES['level_exp_growth']+(level-1)**2*RULES['level_exp_acceleration']


def bonus_percent(seconds, kind):
    return next((step['percent'] for step in reversed(RULES[kind+'_bonuses']) if seconds>=step['seconds']),100)


def initial_character():
    return dict(level=1,exp=0,skill_points=0,skills={},jump_base=2)


def validate_progress(profile):
    unlocks=profile.get('time_skip_unlocked',[])
    if not isinstance(unlocks,list) or any(not isinstance(key,str) or key not in profile['characters'] for key in unlocks):
        raise ValueError('Invalid time skip unlocks')
    if type(profile['gold']) is not int or profile['gold']<0:
        raise ValueError('Invalid saved GOLD')
    if not isinstance(profile['characters'],dict) or 'nabi' not in profile['characters']:
        raise ValueError('Invalid saved characters')
    for character_id,character in profile['characters'].items():
        level,exp,points=character['level'],character['exp'],character['skill_points']
        if type(level) is not int or not 1<=level<=RULES['max_level']:
            raise ValueError('Invalid saved level')
        if type(exp) not in (int,float) or not math.isfinite(exp) or exp<0 or exp>=(level_cost(level) if level<50 else 1):
            raise ValueError('Invalid saved EXP')
        if level==50 and exp!=0:
            raise ValueError('Maximum-level EXP must be zero')
        maximum=budget(level) if 'skills' in character else level-1+(level==50)
        spent=validate_skills(character_id,character['skills']) if 'skills' in character else 0
        if type(points) is not int or not 0<=points or points+spent>maximum:
            raise ValueError('Invalid saved skill points')
    for field in ('transactions','claimed_achievements'):
        if field in profile and not isinstance(profile[field],dict):
            raise ValueError('Invalid saved ledger')
    for receipt in profile.get('claimed_achievements',{}).values():
        if not isinstance(receipt,dict) or type(receipt.get('count',1)) is not int or receipt.get('count',1)<1:
            raise ValueError('Invalid saved achievement stage')
    if 'stats' in profile:
        stats=profile['stats']
        if not isinstance(stats,dict) or any(type(stats.get(key)) is not int or stats[key]<0 for key in ('kills','runs','magpie','squirrel','bee','snake')):
            raise ValueError('Invalid saved achievement counters')
        if type(stats.get('best_time')) not in (int,float) or not math.isfinite(stats['best_time']) or stats['best_time']<0:
            raise ValueError('Invalid saved survival record')
    if not isinstance(profile['settled_runs'],dict):
        raise ValueError('Invalid settlement receipts')
    for run_id,receipt in profile['settled_runs'].items():
        if not isinstance(run_id,str) or not isinstance(receipt,dict) or receipt.get('run_id')!=run_id:
            raise ValueError('Invalid settlement receipt')


def settle_run(profile,world):
    if world.mode!='GAME_OVER' or world.end_reason!='death':
        raise ValueError('Only a completed death can settle rewards')
    if not world.run_id or world.character_id not in profile['characters']:
        raise ValueError('Unknown run or character')
    if type(world.run_exp) is not int or type(world.run_gold) is not int or min(world.run_exp,world.run_gold)<0:
        raise ValueError('Run rewards must be nonnegative integers')
    if not math.isfinite(world.time) or world.time<0:
        raise ValueError('Invalid survival time')
    character=profile['characters'][world.character_id]
    exp_percent=bonus_percent(world.time,'exp')
    gold_percent=bonus_percent(world.time,'gold')
    growth=grow_character(character,Decimal(world.run_exp)*exp_percent/100)
    combat_gold=int((Decimal(world.run_gold)*gold_percent/100).to_integral_value(rounding=ROUND_FLOOR))
    result=dict(run_id=world.run_id,character_id=world.character_id,survival_time=world.time,
                raw_exp=world.run_exp,raw_gold=world.run_gold,exp_percent=exp_percent,gold_percent=gold_percent,
                applied_exp=growth['applied_exp'],overflow_exp=growth['overflow_exp'],converted_gold=growth['converted_gold'],
                combat_gold=combat_gold,gold_gained=combat_gold+growth['converted_gold'],level_before=character['level'],
                level_after=growth['character']['level'],exp_after=growth['character']['exp'],skill_points_gained=growth['points'])
    result['character_after']=growth['character']
    return result


def grow_character(character, amount):
    amount=Decimal(str(amount))
    if not amount.is_finite() or amount<0:
        raise ValueError('Invalid EXP reward')
    level=character['level']
    exp=Decimal(str(character['exp']))
    remaining=amount
    points=0
    while level<RULES['max_level']:
        used=min(remaining,Decimal(level_cost(level))-exp)
        exp+=used
        remaining-=used
        if exp<level_cost(level):
            break
        level+=1
        exp=Decimal(0)
        points+=(2 if 'skills' in character else 1)*(1+(level==RULES['max_level']))
    converted=int((remaining*Decimal(RULES['exp_to_gold'])).quantize(Decimal(1),rounding=ROUND_HALF_UP))
    grown=copy.deepcopy(character)
    grown.update(level=level,exp=float(exp),skill_points=character['skill_points']+points)
    return dict(character=grown,
                applied_exp=float(amount-remaining),overflow_exp=float(remaining),converted_gold=converted,points=points)


assert RULES['max_level']==50 and RULES['level_exp_base']>0 and RULES['level_exp_growth']>=0
assert RULES['level_exp_acceleration']>0
assert Decimal(RULES['exp_to_gold']).is_finite() and Decimal(RULES['exp_to_gold'])>=0
for kind in ('exp','gold'):
    steps=RULES[kind+'_bonuses']
    assert steps and all(math.isfinite(s['seconds']) and s['seconds']>=0 and 101<=s['percent']<=150 for s in steps)
    assert all(a['seconds']<b['seconds'] and a['percent']<=b['percent'] for a,b in zip(steps,steps[1:]))
assert RULES['gold_bonuses'][0]['seconds']>RULES['exp_bonuses'][0]['seconds']
