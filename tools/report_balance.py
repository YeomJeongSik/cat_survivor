"""Build the dated review from preserved before/after measurement snapshots."""
import csv
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.characters import CHARACTERS

OUT=ROOT/'output/balance_v1'
ORDER=('nabi','black','ninja','witch','baby')


def read(name):return json.loads((OUT/f'{name}.json').read_text(encoding='utf-8'))


def main():
    measured,after,campaigns,newcampaigns=map(read,('measured','after_baby','campaigns','after_campaigns'))
    assert all(r.get('completed') for r in (measured,after,campaigns,newcampaigns))
    final=dict(provenance=dict(unchanged_characters='measured.json + campaigns.json',
        baby_after='after_baby.json + after_campaigns.json',
        note='Other character damage, skill costs, monster stats and rewards were not changed.'),
        conditions=measured['conditions'],monster_curve=measured['monster_curve'])
    for keys,before,changed in ((('labs','runs','pressure'),measured,after),
                                (('continuous','dedicated','geared'),campaigns,newcampaigns)):
        for key in keys:
            final[key]=[r for r in before[key] if r['character']!='baby']+changed[key]
            rows=final[key]
            fields=list(dict.fromkeys(k for row in rows for k in row))
            with (OUT/f'{key}.csv').open('w',encoding='utf-8-sig',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields)
                writer.writeheader()
                writer.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v
                                 for k,v in row.items()} for row in rows)
    for key,count in dict(labs=400,runs=180,pressure=10,continuous=30,dedicated=15,geared=30).items():
        assert len(final[key])==count,(key,len(final[key]))
    (OUT/'final_measurements.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# 인게임 난도·캐릭터 수치 밸런스 1차 검증 — 2026-11-26','',
      '실제 게임의 쿨타임·충돌·적 AI·보상 코드를 사용하는 자동 실험이다. 사람의 조작 난도·재미·최적 빌드를 검증한 결과로 해석하지 않는다. 실제 사용자 세이브를 사용하거나 변경하지 않았다. 유료 서비스·외부 API·새 설치는 사용하지 않았다.','',
      '## 적용한 변경','',
      '- 아기냥이 기본 울음: 3초 → 2초, 기본 반경: 85 → 120px. 기본 피해 0.4·츄르 피해 성장·적 HP·재화 보상·다른 캐릭터 수치는 유지했다.',
      '- 아기냥이 최대 주기 강화는 1.85초, 최대 반경 강화는 135px다. 실제 스킬 설명도 변경했다.',
      '- 최고 초기 HP 0.8의 몬스터는 여전히 기본 울음 2회 명중으로 처치한다. 두 명중까지의 공격 주기는 6초에서 4초로 줄었다. 적의 이동·잠복 때문에 실제 처치 시간이 항상 4초인 것은 아니다.',
      '- 텍스트 캐시는 300개를 한꺼번에 삭제하던 방식에서 가장 오래된 항목 1개를 교체하도록 변경했다. 그림·조작·세이브 형식은 바꾸지 않았다.','',
      '## 측정 조건','',
      f'- 피해량 실험 {len(final["labs"])}조건, 시간대 전투 {len(final["runs"])}조건, 20분 상한 자연 전투 {len(final["continuous"])}조건, 전용 스킬 집중 투자 {len(final["dedicated"])}조건, 장비 전투 {len(final["geared"])}조건, 30분 무적 생태 실험 {len(final["pressure"])}조건.',
      '- 레벨 1/10/22/50, 같은 총 스킬 포인트 예산, 공용 투자 0/8/16/58. 특정 최적 빌드가 아닌 고정 분산 투자다. 전용 집중 조건은 Lv.22에서 공용 없이 42포인트를 전용 스킬에 사용했다.',
      '- 자연 전투는 시드 17/41/73의 같은 반응형 봇이다. 현재 공격 범위에 맞춰 접근하며 점프·발판 내려가기·대시·특수 공격을 사용한다. 적 AI·피격·실제 쿨타임을 유지한다. 공격·특수 쿨타임을 강제로 초기화하지 않는다.',
      '- 피해량 실험은 AI를 멈춘 고체력 표적 1/6마리, 거리 50/100/220px, 츄르 0/30/100개, 기본 공격만 사용한 30초 측정이다. 위치는 공전 반경 안쪽에서 빗나갈 수 있고, 아기는 범위 밖의 표적을 맞히지 못한다.',
      '- 장비는 실제 3슬롯의 Common 또는 Legendary +0, 중첩 없는 장비다. 무적 실험은 사망을 막아 후반 압력·수입을 측정하는 별도 실험이며 생존력이나 사람의 수입을 나타내지 않는다.',
      '- 초반 탐색용 baseline.json은 보정 전 봇이므로 최종 순위에 쓰지 않는다. 최종 비교는 보정된 measured.json과 변경 후 아기냥이 재측정을 사용한다.','',
      '## 캐릭터 수치와 실제 적 AI 조건의 결과','',
      '생존 시간은 3개 시드의 중앙값이다. 기본/최대 강화 모두 장비가 없는 고정 레벨 조건이며, 판 안에서 레벨이 오르지는 않는다. 1200초까지 생존한 실험은 상한으로 표시한다.','',
      '| 캐릭터 | 기본 단일 DPS* | Lv.1 생존 중앙값 | Lv.50 생존 중앙값 | Lv.1 평균 처치 |',
      '| --- | ---: | ---: | ---: | ---: |']
    nominal={'nabi':.5/.8,'black':.6/.8,'ninja':.5/.8,'witch':2*.2/2.4,'baby':.4/2}
    for cid in ORDER:
        rows=[x for x in final['continuous'] if x['character']==cid]
        def median(level):
            value=statistics.median(x['elapsed'] for x in rows if x['level']==level)
            return '≥1200초' if value>=1199.9 else f'{value:.1f}초'
        kills=statistics.mean(x['kills'] for x in rows if x['level']==1)
        lines.append(f'| {CHARACTERS[cid]["name"]} | {nominal[cid]:.3f} | {median(1)} | {median(50)} | {kills:.1f} |')
    lines+=['','*츄르 0개·치명타 없음·계속 명중한다고 가정한 정상 상태의 기본 공격 DPS다. 닌자는 3발 합계, 위치는 구슬 2개가 공전 1회에 각각 한 번 명중하는 조건이다. 범위·지연·빗나감·특수 공격은 반영하지 않은 값이므로 이 열만으로 캐릭터 순위를 정하지 않는다.','',
      '### 아기냥이 변경 전후','',
      '| 조건 | 변경 전 | 변경 후 |','| --- | ---: | ---: |']
    for level in (1,50):
        old=statistics.median(x['elapsed'] for x in campaigns['continuous'] if x['character']=='baby' and x['level']==level)
        new=statistics.median(x['elapsed'] for x in newcampaigns['continuous'] if x['level']==level)
        lines.append(f'| Lv.{level} 생존 중앙값 | {old:.1f}초 | {new:.1f}초 |')
    lines+=['| 기본 단일 DPS | 0.133 | 0.200 |',
      '| 기본 울음 반경 | 85px | 120px |','',
      '이 봇 조건에서 주기만 줄인 후보에서는 생존 개선이 일관되지 않았다. 반경과 주기를 함께 조정한 후보는 동일한 세 시드의 초반 생존이 모두 개선됐고, 최대 강화에서도 중앙값이 개선됐다. 피해량과 성장률을 같이 올리는 변경은 하지 않았다.','',
      '## 인게임 난도 곡선','',
      '| 경과 | 생성 간격 | 생존 적 상한 | 다람쥐 HP | 다람쥐 공격 간격 |',
      '| --- | ---: | ---: | ---: | ---: |']
    for seconds in (0,90,180,480,1800):
        row=final['monster_curve'][str(seconds)]
        enemy=row['monsters']['squirrel']
        lines.append(f'| {seconds}초 | {row["spawn_interval"]:.2f}초 | {row["cap"]} | {enemy["max_hp"]:.2f} | {enemy["attack_interval"]:.2f}초 |')
    lines+=['','8분 이후 HP·생성 간격·공격 속도는 상한에 도달하고 적 조합만 순환한다. 후기 실험은 HP가 계속 무한 증가하는 조건이 아니다. 자연 전투에서 발생한 사망을 버그나 불가능한 회피로 단정하지 않았다. 캐릭터 역할과 봇의 경로 선택 영향을 함께 고려해야 한다.','',
      '## 재화·성장 — 30분 무적 실험','',
      'Lv.1 고정 상태에서 30분 전투 후 사망한다고 가정한 실제 정산 코드의 결과다. 사람의 달성 가능한 수입이나 예상 플레이 시간으로 사용하면 안 된다. 업적 보상·장비 보너스는 포함하지 않는다.','',
      '| 캐릭터 | 처치 | 츄르 | 정산 GOLD | 정산 후 레벨 |','| --- | ---: | ---: | ---: | ---: |']
    for cid in ORDER:
        row=next(x for x in final['pressure'] if x['character']==cid and x['level']==1)
        lines.append(f'| {CHARACTERS[cid]["name"]} | {row["kills"]} | {row["pickups"]} | {row["settled_gold"]} | {row["projected_level"]} |')
    lines+=['','위치냥이는 약한 초반과 구슬 성장 이후의 강한 후반이 함께 나타났다. 후반의 처치·수입 격차가 커서 실제 사람 플레이로 성장 속도와 생존 난도를 확인한 뒤 다음 조정을 결정해야 한다. Lv.50의 GOLD에는 넘친 EXP의 GOLD 전환이 포함되므로 Lv.1 수입과 직접 비교하지 않는다.','',
      '## 실제 화면·음원 성능','']
    for name,title in (('soak_baseline','변경 전 30분 연속 검사'),('soak_after','변경 후 포화 부하 재검사')):
        path=OUT/f'{name}.json'
        if not path.exists():continue
        result=read(name)
        rows=[x for x in result['samples'] if x['frames']]
        lines.append(f'### {title}')
        lines+=['',f'- 상태: {"완료" if result.get("completed") else "진행 중"}, 실제 경과 {result.get("elapsed_seconds",rows[-1]["elapsed"] if rows else 0):.1f}초. 렌더러: {result["host"].get("renderer","확인 불가")}.']
        if rows:
            frames=sum(x['frames'] for x in rows)
            mean=sum(x['work_ms']['mean']*x['frames'] for x in rows)/frames
            p95=max(x['work_ms']['p95'] for x in rows)
            lines.append(f'- 프레임 처리 평균 {mean:.2f}ms, 구간별 p95 중 최댓값 {p95:.2f}ms. 이 p95는 전체 프레임을 합친 p95가 아니다.')
            lines.append(f'- 50ms 초과 프레임 간격 {sum(x["frames_over_50_ms"] for x in rows)}회. 캐릭터·창 전환 직후 5초는 측정에서 제외했다.')
            lines.append(f'- 관측된 최대 생존 적 {max(x["peak_enemies"] for x in rows)}, 최대 구슬 {max(x["peak_orbs"] for x in rows)}. 둘이 같은 프레임의 수치라는 뜻은 아니다.')
            lines.append(f'- 프로세스 전용 메모리 {min(x["private_mb"] for x in rows):.1f}~{max(x["private_mb"] for x in rows):.1f}MB, 글자 캐시 최대 {max(x["labels"] for x in rows)}개. VRAM은 측정하지 않았다.')
        lines+=['']
    lines+=['측정 장치는 AMD Ryzen 9 5900HX 환경이며 목표 저사양 장치의 대체 검증이 아니다. 초기에는 여러 모델 검사 프로세스가 함께 실행됐고, 재검사 일부에서는 두 SDL 검사 창이 함께 실행됐다. 따라서 미세한 FPS 차이를 변경 효과로 단정하지 않는다. 60 FPS의 처리 예산은 약 16.67ms지만, 검사 루프의 sleep·창 합성·다른 프로세스가 실제 프레임 간격에 영향을 준다.','',
      '동일한 텍스트 캐시 교체 실험 12회에서 전체 삭제 방식의 p95는 20.13ms, 단일 교체 방식은 6.73ms였다. 이 국소 실험은 캐시 교체 비용의 개선 근거이며 긴 프레임의 모든 원인을 제거했다는 뜻은 아니다.','',
      '## 남은 검증과 다음 결정','',
      '- 회귀 검사: unittest 234개 통과. 기존 강화 업적 검사의 확률적 성공 가정은 성공/실패를 각각 명시적으로 고정하도록 보정했다.',
      '- 실제 사람 플레이: 초보·숙련 조작에서 아기냥이의 접근 부담, 위치냥이의 초반 생존과 성장 이후 난도, 닌자 막타 연쇄의 사용성을 확인한다.',
      '- 저사양 장치: 실제 GPU·CPU·RAM 사양을 기록하고 브라우저·메신저 동시 실행 조건에서 60 FPS와 긴 프레임을 다시 확인한다.',
      '- 구매·성장 체감: 자동 실험의 수입을 그대로 가격 조정 근거로 삼지 않고 실제 사망 정산·업적·반복 플레이·장비 투자까지 포함해 확인한다.',
      '- 남아 있는 긴 프레임은 모델/그리기/캐시/GC/드라이버 구간별 계측으로 원인을 좁힌다. 낮은 평균 시간만으로 끊김이 해결됐다고 판단하지 않는다.',
      '- 다음 조정은 한 종류씩 적용하고 같은 시드·빌드·거리·시간 조건으로 재측정한다. 캐릭터의 단일 대상 DPS를 일괄 동일하게 만들지 않는다.','',
      '## 재실행과 원본 기록','',
      '게임 Python만 사용한다. 다음 current 태그는 당일 기록을 덮어쓰지 않는다.','',
      '```powershell',
      '.venv/Scripts/python.exe tools/measure_balance.py --tag current --pressure-levels 1 50',
      '.venv/Scripts/python.exe tools/measure_balance.py --tag campaign_current --campaign-only',
      '.venv/Scripts/python.exe tools/balance_soak.py --seconds 1800 --tag soak_current',
      '.venv/Scripts/python.exe tools/balance_soak.py --seconds 180 --tag saturation_current --saturated',
      '.venv/Scripts/python.exe -m unittest discover -s tests -p "test_*.py"',
      '```','',
      '원본 JSON·CSV·파일 해시는 output/balance_v1/에 있다. final_measurements.json은 변경하지 않은 캐릭터의 기존 측정과 아기냥이 변경 후 측정을 출처와 함께 합친 자료다. tools/report_balance.py는 보존된 당일 스냅샷으로 이 문서를 다시 생성한다. tools/measure_endless.py도 현재 측정기로 연결하여 옛 공격력·탄환 방식의 잘못된 명중 횟수를 출력하지 않도록 했다.','']
    path=ROOT/'docs/BALANCE_REVIEW_2026-11-26.md'
    path.write_text('\n'.join(lines),encoding='utf-8')
    print(path)


if __name__=='__main__':main()
