"""Timing and display values for the result screen's reward count-up."""


def ease_out(progress):
    return 1-(1-progress)**3


class RewardCountup:
    BASE_TIME=.58
    BONUS_TIME=.72
    CONVERSION_TIME=.88

    def __init__(self,result):
        self.result=result
        self.clock=0.
        self.exp_with_bonus=result['applied_exp']+result['overflow_exp']
        self.has_bonus=any(result[f'raw_{kind}'] and result[f'{kind}_percent']>100
                           for kind in ('exp','gold'))
        self.bonus_end=self.BASE_TIME+(self.BONUS_TIME if self.has_bonus else 0.)
        self.duration=self.bonus_end+(self.CONVERSION_TIME if result['overflow_exp'] else 0.)

    @property
    def ready(self):
        return self.clock>=self.duration

    def update(self,dt):
        self.clock=min(self.duration,self.clock+dt)

    def skip(self):
        self.clock=self.duration

    def frame(self):
        result=self.result
        if self.ready:
            return 'done',1.,result['applied_exp'],result['gold_gained']
        if self.clock<self.BASE_TIME:
            fraction=self.clock/self.BASE_TIME
            weight=ease_out(fraction)
            return 'base',fraction,result['raw_exp']*weight,int(result['raw_gold']*weight)
        if self.clock<self.bonus_end:
            fraction=(self.clock-self.BASE_TIME)/self.BONUS_TIME
            weight=ease_out(fraction)
            exp=result['raw_exp']+(self.exp_with_bonus-result['raw_exp'])*weight
            gold=result['raw_gold']+int((result['combat_gold']-result['raw_gold'])*weight)
            return 'bonus',fraction,exp,gold
        fraction=(self.clock-self.bonus_end)/self.CONVERSION_TIME
        weight=ease_out(fraction)
        exp=result['applied_exp']+result['overflow_exp']*(1-weight)
        gold=result['combat_gold']+int(result['converted_gold']*weight)
        return 'conversion',fraction,exp,gold
