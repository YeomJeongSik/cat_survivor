"""Deterministic profile operations; one journaled request commits atomically."""
import json
from pathlib import Path
from .rewards import initial_character, grow_character
from .achievements import ACHIEVEMENTS, can_claim, details
from .equipment import apply_equipment
from .characters import CHARACTERS
from .skills import upgrade
from .time_skip import COST, unlocked as skip_unlocked

SHOP=json.loads((Path(__file__).resolve().parents[1]/'config/shop.json').read_text(encoding='utf-8'))


def apply_operation(profile,operation,args,rng,request_id,gacha_pool=None):
    if operation=='time_skip':
        key=args.get('character_id')
        if not isinstance(key,str) or key!=profile['selected_character_id'] or not skip_unlocked(profile,key):
            raise ValueError('이 고양이로 먼저 1분 30초를 넘겨야 합니다.')
        if profile['gold']<COST:
            raise ValueError('시간 이동에는 50 GOLD가 필요합니다.')
        profile['gold']-=COST
        return dict(character_id=key,cost=COST)
    if operation=='buy_exp_potion':
        key=args.get('character_id')
        if not isinstance(key,str) or key!=profile['selected_character_id'] or key not in profile['characters']:
            raise ValueError('현재 선택한 고양이에게만 사용할 수 있습니다.')
        character=profile['characters'][key]
        if character['level']>=50:raise ValueError('최고 레벨 고양이는 경험치 물약을 구매할 수 없습니다.')
        potion=SHOP['exp_potion']
        count=args.get('count',1)
        if type(count) is not int or count<1:raise ValueError('구매 수량은 1개 이상이어야 합니다.')
        cost=potion['price']*count
        if profile['gold']<cost:raise ValueError('GOLD가 부족합니다.')
        growth=grow_character(character,potion['exp']*count)
        profile['characters'][key]=growth['character']
        profile['gold']+=growth['converted_gold']-cost
        return dict(message=f'{CHARACTERS[key]["name"]} EXP +{growth["applied_exp"]:g}',
                    character_id=key,count=count,exp=growth['applied_exp'],converted_gold=growth['converted_gold'],cost=cost)
    if operation=='buy_character':
        key=args.get('character_id')
        if not isinstance(key,str) or key not in CHARACTERS or not CHARACTERS[key].get('price'):
            raise ValueError('Unknown character')
        if key in profile['characters']:
            raise ValueError('Already owned')
        price=CHARACTERS[key]['price']
        if profile['gold']<price:
            raise ValueError('GOLD가 부족합니다.')
        profile['gold']-=price
        profile['characters'][key]=initial_character()
        return {'message':CHARACTERS[key]['name']+'를 구매했습니다.'}
    if operation=='upgrade_skill':
        key=args.get('character_id')
        if not isinstance(key,str) or key not in profile['characters'] or key not in CHARACTERS:
            raise ValueError('보유하지 않은 캐릭터입니다.')
        upgrade(key,profile['characters'][key],args.get('skill_id'))
        return {'message':'스킬을 강화했습니다.'}
    if operation=='claim_achievement':
        achievement=next((a for a in ACHIEVEMENTS if a['id']==args.get('achievement_id')),None)
        key=args.get('character_id')
        if achievement is None or key not in profile['characters']:
            raise ValueError('Unknown achievement or character')
        offer=details(profile,achievement)
        if achievement.get('repeat') and args.get('stage')!=offer['stage']:
            raise ValueError('반복 업적 단계가 변경되었습니다. 목록에서 다시 선택하세요.')
        if not can_claim(profile,achievement):
            raise ValueError('업적 조건을 아직 달성하지 못했습니다.')
        growth=grow_character(profile['characters'][key],offer['exp'])
        profile['characters'][key]=growth['character']
        gold=offer['gold']+growth['converted_gold']
        profile['gold']+=gold
        profile['claimed_achievements'][achievement['id']]=dict(character_id=key,exp=growth['applied_exp'],gold=gold,count=offer['stage'])
        return dict(message='업적 보상을 수령했습니다.',exp=growth['applied_exp'],gold=gold)
    return apply_equipment(profile,operation,args,rng,request_id,gacha_pool=gacha_pool)
