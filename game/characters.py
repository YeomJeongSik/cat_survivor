"""Playable character definitions shared by model, storage and lobby."""
BLACK_PRICE = 500

CHARACTERS = {
    'nabi': {
        'name': '나비',
        'skin': 'tobi_default',
        'story': ('햇볕 좋은 캠퍼스를 누비는 고양이.', '발바닥 투사체로 날아드는 적을 막는다.'),
        'features': '원거리 · 마우스 조준',
    },
    'black': {
        'name':'흑냥이','skin':'black','price':BLACK_PRICE,
        'story':('캠퍼스 골목을 지키는 근접 고양이.', '가까운 적을 발톱으로 한꺼번에 공격한다.'),
        'features':'근접 · 부채꼴 발톱',
    },
    'witch':dict(name='위치냥이',skin='witch',price=500,story=('별빛을 모으는 천문대 고양이.','한 판에서 츄르를 모으면 구슬이 늘어난다.'),features='구슬 성장 · 특수 2배'),
    'ninja':dict(name='닌자냥이',skin='ninja',price=500,story=('이세계에서 온 표창의 고수.','한 번 공격하면 표창 세 개를 연이어 던진다.'),features='3연발 표창 · 처치 연쇄'),
    'baby':dict(name='아기냥이',skin='baby',price=500,story=('캠퍼스의 작은 막내 고양이.','츄르를 모아 우렁찬 울음을 키운다.'),features='자동 울음 · 누적 성장'),
}
