"""Achievements read settled runs and committed transactions, never live attempts."""
from .equipment import discovered_equipment
from .skills import validate_skills

ACHIEVEMENTS=(
    dict(id='first_hunt',name='첫 사냥',description='적 처치',metric='kills',target=1,gold=30,exp=60),
    dict(id='hunter',name='캠퍼스 사냥꾼',description='적 처치',metric='kills',target=100,gold=100,exp=300),
    dict(id='bee_hunter',name='벌 퇴치',description='벌 처치',metric='bee',target=30,gold=0,exp=360),
    dict(id='crow_hunter',name='하늘의 수호자',description='까마귀 처치',metric='magpie',target=50,gold=100,exp=400),
    dict(id='snake_hunter',name='풀숲 탐험가',description='뱀 처치',metric='snake',target=30,gold=100,exp=400),
    dict(id='squirrel_hunter',name='발판 지킴이',description='다람쥐 처치',metric='squirrel',target=50,gold=0,exp=450),
    dict(id='survivor',name='긴 산책',description='한 판 생존 시간(초)',metric='best_time',target=180,gold=0,exp=450),
    dict(id='veteran',name='캠퍼스의 전설',description='한 판 생존 시간(초)',metric='best_time',target=600,gold=150,exp=1200),
    dict(id='first_draw',name='나만의 보물',description='장비 뽑기 누적 횟수',metric='draws',target=1,gold=50,exp=100),
    dict(id='ten_draws',name='상자 속의 설렘',description='장비 뽑기 누적 횟수',metric='draws',target=10,gold=150,exp=400),
    dict(id='collector',name='고양이 수집가',description='발견한 장비 종류(등급별)',metric='collection',target=10,gold=200,exp=600),
    dict(id='fully_dressed',name='산책 준비 완료',description='동시에 장착한 장비',metric='equipped',target=3,gold=150,exp=400),
    dict(id='first_enhance',name='반짝이는 첫 손질',description='장비 강화 성공 횟수',metric='enhancements',target=1,gold=50,exp=150),
    dict(id='master_enhance',name='손질의 달인',description='장비 강화 성공 횟수',metric='enhancements',target=10,gold=200,exp=600),
    dict(id='first_stack',name='겹겹이 쌓은 애정',description='장비 중첩 횟수',metric='stacks',target=1,gold=75,exp=200),
    dict(id='first_skill',name='성장의 첫 발자국',description='전체 캐릭터의 스킬 투자 포인트',metric='skills',target=1,gold=30,exp=100),
    dict(id='skill_apprentice',name='젤리 연구가',description='전체 캐릭터의 스킬 투자 포인트',metric='skills',target=10,gold=100,exp=400),
    dict(id='skill_expert',name='나만의 전투 방식',description='전체 캐릭터의 스킬 투자 포인트',metric='skills',target=40,gold=200,exp=1200),
    dict(id='skill_master',name='완성된 발자국',description='한 캐릭터의 스킬 투자 포인트',metric='character_skills',target=100,gold=500,exp=3000),
    dict(id='friends',name='둘이 걷는 캠퍼스',description='보유한 캐릭터',metric='characters',target=2,gold=100,exp=400),
    dict(id='all_friends',name='모두 모여라',description='보유한 캐릭터',metric='characters',target=5,gold=500,exp=1800),
    dict(id='growing_cat',name='어엿한 사냥꾼',description='캐릭터 최고 레벨',metric='level',target=10,gold=200,exp=600),
    dict(id='seasoned_cat',name='노련한 발걸음',description='캐릭터 최고 레벨',metric='level',target=30,gold=500,exp=3000),
    dict(id='repeat_hunt',name='끝없는 사냥',description='이번 단계 적 처치',metric='kills',target=100,gold=60,exp=300,repeat=True),
    dict(id='repeat_runs',name='매일의 산책',description='이번 단계 정산한 판',metric='runs',target=3,gold=60,exp=300,repeat=True),
    dict(id='repeat_draws',name='다음 보물을 찾아서',description='이번 단계 장비 뽑기',metric='draws',target=10,gold=150,exp=500,repeat=True),
    dict(id='repeat_enhance',name='꾸준한 손질',description='이번 단계 강화 성공',metric='enhancements',target=5,gold=100,exp=400,repeat=True),
    dict(id='repeat_stack',name='차곡차곡',description='이번 단계 장비 중첩',metric='stacks',target=3,gold=100,exp=400,repeat=True),
)


def details(profile,achievement):
    stage=profile['claimed_achievements'].get(achievement['id'],{}).get('count',0)+1 if achievement.get('repeat') else 1
    return dict(achievement,stage=stage,target=achievement['target']*stage,
                baseline=achievement['target']*stage*(stage-1)//2,
                gold=achievement['gold']*stage,exp=achievement['exp']*stage)


def metric_value(profile,metric):
    characters=profile['characters'].values()
    if metric in ('skills','character_skills'):
        invested=[validate_skills(key,c.get('skills',{})) for key,c in profile['characters'].items()]
        return sum(invested) if metric=='skills' else max(invested)
    if metric=='characters':return len(profile['characters'])
    if metric=='level':return max(c['level'] for c in characters)
    if metric=='equipped':return sum(item is not None for item in profile['equipment_slots'])
    if metric=='collection':return len(discovered_equipment(profile))
    if metric in ('draws','enhancements','stacks'):
        total=0
        for record in profile.get('transactions',{}).values():
            operation,result=record['operation'],record['result']
            if metric=='draws' and operation=='gacha':total+=result.get('count',record['args'].get('count',1))
            elif metric=='enhancements' and operation=='enhance':total+=bool(result.get('success'))
            elif metric=='stacks' and operation=='stack':total+=1
        return total
    return profile['stats'][metric]


def claimed(profile,achievement):
    return not achievement.get('repeat') and achievement['id'] in profile['claimed_achievements']


def progress(profile,achievement):
    offer=details(profile,achievement)
    return min(offer['target'],max(0,metric_value(profile,achievement['metric'])-offer['baseline']))


def can_claim(profile,achievement):
    return not claimed(profile,achievement) and progress(profile,achievement)>=details(profile,achievement)['target']


def ordered_achievements(profile):
    return sorted(ACHIEVEMENTS,key=lambda achievement:0 if can_claim(profile,achievement) else 2 if claimed(profile,achievement) else 1)
