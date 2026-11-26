"""Skill-driven attacks and timers; World owns movement, enemies and settlement."""
import math
from .skills import combat_stats, COMBAT

CLAW_CONTACT_MARGIN=15


def claw_arc(x,y,heading,radius,spread):
    half=math.radians(spread)/2
    reach=radius+CLAW_CONTACT_MARGIN
    return [(x+math.cos(heading-half+2*half*i/24)*reach,
             y+math.sin(heading-half+2*half*i/24)*reach) for i in range(25)]


class Combat:
    def init_combat(self, ranks):
        if ranks is not None and not isinstance(ranks,dict):
            raise ValueError('Invalid combat skill ranks')
        self.skill_ranks = dict(ranks or {})
        self.stats = combat_stats(self.character_id,self.skill_ranks)
        s = self.stats
        b=self.bonuses
        s['hp']+=int(b['max_hp'])
        s['jumps']+=int(b['extra_jumps'])
        s['dashes']+=int(b['extra_dashes'])
        s['stock']+=int(b['extra_specials'])
        s['crit']=min(1.,s['crit']+b['crit'])
        s['crit_damage']+=b['crit_damage']
        s['basic_cooldown']*=1-b['basic_reduction']
        s['special_cooldown']*=1-b['special_reduction']
        if self.character_id=='baby':s['interval']*=1-b['basic_reduction']
        self.max_hp,self.ammo_max,self.dash_max = s['hp'],s['ammo'],s['dashes']
        self.special_max = s['stock']
        self.cat.hp,self.cat.ammo,self.cat.dash_charges = self.max_hp,self.ammo_max,self.dash_max
        self.cat.ammo_cd=0.
        self.cat.pierce_charges=self.special_max if s['unlock'] else 0
        self.cat.special_cd=0.
        self.attack_multiplier *= s['attack']
        self.move_multiplier *= s['move']
        self.dash_cooldown *= s['dash_cd']
        self.pickups = 0
        self.reward_remainders=dict(exp=0.,gold=0.)
        self.kill_heal_count=0
        self.delayed = []
        self.volley_left = 0
        self.next_throw = 0.
        self.rush_until = self.busy_until = 0.
        self.buff_start = None
        self.buff_end = 0.
        self.final_howl = False
        self.howl_progress = 0.
        self.orbit_angle = 0.
        self.orbit_hits = {}
        self.bonus_orbs = 0
        self.recall_hits = set()
        self.orb_positions = []
        self.leech_at = 0.
        self.regen_at = s['regen']
        self.lunge = None
        self.lunge_hits = set()
        self.pulses = []

    def chance(self, value):
        return value>0 and self.rng.random()<min(1.,value)

    def attack_damage(self, special=False):
        s = self.stats
        return self.attack_multiplier*(s['special'] if special else s['basic']+s['growth']*self.pickups)

    def hit_enemy(self, enemy, damage, *, direct=True, critical=True, refund=False):
        if not enemy.exposed:
            return False
        if critical and self.chance(self.stats['crit']):
            damage *= self.stats['crit_damage']
        killed = enemy.damage(damage)
        self.events.append('enemy_hit')
        if direct and self.time>=self.leech_at:
            self.leech_at=self.time+3
            chance=self.stats['leech']
            period=self.stats['blood']
            if period and self.time>=period and self.time%period<20:
                chance*=2
            if self.chance(chance):
                self.heal()
        if killed:
            self.run_kills[enemy.species]+=1
            self.gain_rewards(enemy.exp_reward,enemy.gold_reward)
            if self.bonuses['kill_heal']:
                self.kill_heal_count+=1
                if self.kill_heal_count>=math.ceil(1/self.bonuses['kill_heal']-1e-9):
                    self.kill_heal_count=0
                    self.heal()
            self.events.append('enemy_death')
            if refund and self.stats['reset']:
                self.cat.pierce_charges=min(self.special_max,self.cat.pierce_charges+1)
                if self.cat.pierce_charges==self.special_max:self.cat.special_cd=0.
        return killed

    def heal(self):
        self.cat.hp=min(self.max_hp,self.cat.hp+1)
        self.cat.heal_left=.6
        self.events.append('heal')

    def gain_rewards(self,exp,gold):
        # Carry fractional bonuses so many small pickups receive the full bonus.
        for kind,amount in (('exp',exp),('gold',gold)):
            total=amount*(1+self.bonuses[kind+'_bonus'])+self.reward_remainders[kind]
            whole=math.floor(total+1e-9)
            self.reward_remainders[kind]=total-whole
            setattr(self,'run_'+kind,getattr(self,'run_'+kind)+whole)

    def collect_churu(self):
        self.pickups+=1
        self.gain_rewards(COMBAT['churu_reward']['exp'],COMBAT['churu_reward']['gold'])
        # At radius 112.5, doubling 12 orbs keeps the 28px orbs from overlapping.
        if (self.character_id=='witch' and self.pickups%COMBAT['witch_churu_per_orb']==0
                and self.stats['orbs']+self.bonus_orbs<COMBAT['witch_max_orbs']):
            self.bonus_orbs+=1
            # Redistribution must not create swept hits along the old orb paths.
            self.orb_positions=[]

    def recover_attack_cooldowns(self,dt):
        c,s=self.cat,self.stats
        c.ammo_cd=max(0.,c.ammo_cd-dt)
        if c.ammo_cd<1e-9:c.ammo_cd=0.
        c.ammo=int(c.ammo_cd==0)
        if s['unlock'] and c.pierce_charges<self.special_max:
            c.special_cd-=dt
            while c.special_cd<=1e-9 and c.pierce_charges<self.special_max:
                c.pierce_charges+=1
                c.special_cd+=s['special_cooldown']
            if c.pierce_charges==self.special_max:c.special_cd=0.
        elif not s['unlock']:
            c.pierce_charges=0
            c.special_cd=0.

    def use_ammo(self):
        if not self.cat.ammo or self.cat.ammo_cd>0:
            self.events.append('empty')
            return False
        if not self.chance(self.bonuses['free_attack']):
            self.cat.ammo=0
            self.cat.ammo_cd=self.stats['basic_cooldown']
        return True

    def projectile(self, damage, *, piercing=False, angle=None, homing=False, mini=False):
        from .model import Projectile
        dx,dy=self.aim_direction() if angle is None else (math.cos(angle),math.sin(angle))
        s=self.stats
        self.projectiles.append(Projectile(self.cat.x,self.cat.y+26,dx=dx,dy=dy,piercing=piercing,
            damage=damage,speed=s['speed'],visual_scale=(1.25*s['special_size'] if piercing else .5 if mini else s['size']),
            homing=homing,mini=mini,infection=s['infection'] if self.character_id=='ninja' else 0.))
        self.cat.attack_left=.3
        self.events.append('shot')

    def shoot(self,piercing=False):
        if self.mode!='PLAYING' or self.time_skip_elapsed is not None or self.lunge is not None:
            return
        c,s=self.cat,self.stats
        if piercing:
            if not s['unlock'] or not c.pierce_charges:
                self.events.append('empty')
                return
            if self.character_id in ('witch','baby') and self.buff_start is not None:
                return
            if self.character_id=='black' and self.time<self.busy_until:
                return
            if c.pierce_charges==self.special_max:
                c.special_cd=s['special_cooldown']
            c.pierce_charges-=1
            self.volley_left=0
            if self.character_id=='black':
                direction=self.aim_direction()
                damage=self.attack_damage(True)
                self.claw(direction,damage,s['special_radius'],s['special_angle'],True)
                self.busy_until=self.time+.3
                if s['double']:
                    self.delayed.append((self.time+.3,'claw',(direction,damage*s['double'],s['special_radius'],s['special_angle'],True)))
                if self.time>=self.rush_until and self.chance(s['rush']):
                    self.rush_until=self.time+3
            elif self.character_id=='ninja':
                self.lunge=dict(direction=self.aim_direction(),left=s['dash_length'])
                c.dash_left=0
                c.dash_guard=0
                c.dash_queue.clear()
                self.lunge_hits=set()
                c.attack_left=.12
                self.events.append('shot')
            elif self.character_id in ('witch','baby'):
                self.buff_start=self.time
                self.buff_end=self.time+s['duration']
                self.recall_hits=set()
                self.events.append('shot')
            else:
                self.projectile(self.attack_damage(True),piercing=True)
                for _ in range(s['minis']):
                    self.projectile(self.attack_multiplier*s['mini'],homing=True,mini=True)
            return
        if self.character_id in ('witch','baby') or self.time<self.busy_until:
            return
        if self.character_id=='ninja':
            if self.volley_left:
                return
            if self.use_ammo():
                self.volley_left=3
                self.throw()
        elif self.use_ammo():
            c.shot_cd=s['interval']
            if self.character_id=='black':
                self.claw(self.aim_direction(),self.attack_damage(),s['radius'],s['angle'])
            else:
                if self.chance(s['spread']):
                    dx,dy=self.aim_direction()
                    angle=math.atan2(dy,dx)
                    for offset in (0,math.radians(27.5),-math.radians(27.5)):
                        self.projectile(self.attack_damage(),angle=angle+offset)
                else:
                    self.projectile(self.attack_damage())

    def throw(self):
        self.volley_left-=1
        self.projectile(self.attack_damage())
        self.next_throw=self.time+self.stats['interval']
        self.cat.shot_cd=self.stats['interval']

    def claw(self,direction,damage,radius,angle,special=False):
        c=self.cat
        dx,dy=direction
        c.facing=1 if dx>=0 else -1
        c.attack_left=.3
        self.swings.append((c.x,c.y+26,math.atan2(dy,dx),radius,self.time,special,angle))
        for enemy in self.enemies:
            ex,ey=enemy.x-c.x,enemy.y-c.y-26
            length=math.hypot(ex,ey)
            if enemy.exposed and length<=radius+CLAW_CONTACT_MARGIN and (length<1e-9 or (ex*dx+ey*dy)/length>=math.cos(math.radians(angle/2))):
                self.hit_enemy(enemy,damage)
        self.events.append('shot')

    def update_lunge(self,dt):
        from .model import segment_hit, WORLD_WIDTH, BALANCE
        c=self.cat
        lunge=self.lunge
        dx,dy=lunge['direction']
        step=min(lunge['left'],self.stats['dash_length']/ .12*dt)
        old_x,old_y=c.x,c.y
        c.x=max(26,min(WORLD_WIDTH-26,c.x+dx*step))
        c.y=max(BALANCE['ground'],min(530,c.y+dy*step))
        c.facing=1 if dx>=0 else -1
        c.vx=c.vy=0.
        c.grounded=False
        if c.state!='DASH':
            c.enter('DASH')
        self.trails.append((old_x,old_y,c.facing,self.time))
        self.swings.append((c.x,c.y+26,math.atan2(dy,dx),45,self.time,True,0))
        for enemy in self.enemies:
            if enemy.exposed and id(enemy) not in self.lunge_hits and segment_hit(old_x,old_y+26,c.x,c.y+26,enemy.box(self.stats['dash_width']/2)) is not None:
                self.lunge_hits.add(id(enemy))
                self.hit_enemy(enemy,self.attack_damage(True),refund=True)
        lunge['left']-=step
        blocked=abs(c.x-old_x-dx*step)>.001 or abs(c.y-old_y-dy*step)>.001
        if lunge['left']<=1e-8 or blocked:
            self.lunge=None
        c.clock+=dt

    def howl(self,damage,radius,second=False):
        c=self.cat
        self.pulses.append((c.x,c.y+26,radius,self.time))
        c.attack_left=.3
        for e in self.enemies:
            if e.exposed and math.hypot(e.x-c.x,e.y-c.y-26)<=radius+15:
                self.hit_enemy(e,damage)
        self.events.append('shot')
        if not second and self.stats['double']:
            self.delayed.append((self.time+.3,'howl',(damage*self.stats['double'],radius,True)))

    def orbit_boost(self):
        if self.buff_start is None:
            return 0.
        elapsed=self.time-self.buff_start
        remaining=self.buff_end-self.time
        return max(0.,min(1.,elapsed,remaining/.25))

    def update_combat(self,dt):
        self.recover_attack_cooldowns(dt)
        s,c=self.stats,self.cat
        if s['regen'] and self.time+1e-9>=self.regen_at:
            self.heal()
            self.regen_at+=s['regen']
        due=[event for event in self.delayed if event[0]<=self.time+1e-9]
        self.delayed=[event for event in self.delayed if event[0]>self.time+1e-9]
        for _,kind,args in due:
            if kind=='claw': self.claw(*args)
            else: self.howl(*args)
        if self.volley_left and self.time+1e-9>=self.next_throw:
            self.throw()
        if self.character_id=='black' and self.time<self.rush_until and c.shot_cd<=0 and self.time>=self.busy_until:
            self.claw(self.aim_direction(),self.attack_damage(),s['radius'],s['angle'])
            c.shot_cd=.3
        if self.buff_start is not None and self.time+1e-9>=self.buff_end:
            if self.character_id=='baby': self.final_howl=bool(s['final'])
            self.buff_start=None
        if self.character_id=='baby':
            self.howl_progress+=dt*(s['boost_speed'] if self.buff_start is not None else 1)
            if self.howl_progress+1e-9>=s['interval']:
                self.howl_progress-=s['interval']
                if self.chance(self.bonuses['free_attack']):
                    self.howl_progress=s['interval']
                damage=self.attack_damage()
                radius=s['radius']*(s['boost_range'] if self.buff_start is not None else 1)
                # The follow-up snapshots the ordinary hit, excluding the one-use finale.
                self.howl(damage*(1+s['final'] if self.final_howl else 1),radius,second=True)
                self.final_howl=False
                if s['double']:
                    self.delayed.append((self.time+.3,'howl',(damage*s['double'],radius,True)))
        elif self.character_id=='witch':
            boost=self.orbit_boost()
            old_positions=self.orb_positions
            self.orbit_angle+=dt*math.tau/s['period']*(1+(s['boost_speed']-1)*boost)
            radius=s['radius']*(1+(s['boost_range']-1)*boost)
            count=s['orbs']+self.bonus_orbs
            angles=[i*math.tau/count for i in range(count)]
            # Preserve ordinary orb IDs and paths when temporary orbs appear or disappear.
            if self.buff_start is not None:
                angles += [(i+.5)*math.tau/count for i in range(count)]
            self.orb_positions=[(c.x+math.cos(self.orbit_angle+angle)*radius,
                                 c.y+26+math.sin(self.orbit_angle+angle)*radius) for angle in angles]
            from .model import segment_hit
            recalling=self.buff_start is not None and self.buff_end-self.time<=.25+1e-9
            live={id(e) for e in self.enemies if e.exposed}
            self.orbit_hits={k:v for k,v in self.orbit_hits.items() if k[1] in live and v>self.time}
            for i,(x,y) in enumerate(self.orb_positions):
                old=old_positions[i] if i<len(old_positions) else (x,y)
                for e in self.enemies:
                    if e.exposed and segment_hit(*old,x,y,e.box(14)) is not None:
                        key=(i,id(e))
                        if key not in self.orbit_hits:
                            self.orbit_hits[key]=self.time+(0. if self.chance(self.bonuses['free_attack']) else s['basic_cooldown'])
                            self.hit_enemy(e,self.attack_damage())
                        if recalling and s['recall'] and id(e) not in self.recall_hits and e.exposed:
                            self.recall_hits.add(id(e))
                            self.hit_enemy(e,self.attack_damage()*s['recall'])
        self.pulses=[p for p in self.pulses if self.time-p[3]<.3]

    def update_projectiles(self,dt):
        from .model import BALANCE, WORLD_WIDTH, segment_hit
        for p in self.projectiles:
            p.clock+=dt
            if p.homing:
                targets=[e for e in self.enemies if e.targetable]
                if targets:
                    target=min(targets,key=lambda e:(e.x-p.x)**2+(e.y-p.y)**2)
                    length=math.hypot(target.x-p.x,target.y-p.y)
                    if length>1e-9: p.dx,p.dy=(target.x-p.x)/length,(target.y-p.y)/length
            old_x,old_y=p.x,p.y
            speed=p.speed if p.speed is not None else BALANCE['projectile_speed']
            p.x+=p.dx*speed*dt
            p.y+=p.dy*speed*dt
            p.enter('FLY',reset_clock=False)
            hits=sorted(((t,e) for e in self.enemies if e.exposed and not any(e is hit for hit in p.hit_enemies)
                         and (t:=segment_hit(old_x,old_y,p.x,p.y,e.box(5*p.scale))) is not None),key=lambda pair:pair[0])
            for _,e in hits if p.piercing else hits[:1]:
                p.hit_enemies.append(e)
                damage=p.damage if p.damage is not None else self.attack_multiplier
                self.hit_enemy(e,damage)
                if self.chance(p.infection):
                    for target in self.enemies:
                        if target is not e and target.exposed and math.hypot(target.x-e.x,target.y-e.y)<=self.stats['infection_radius']:
                            self.hit_enemy(target,damage*.1,direct=False,critical=False)
                if not p.piercing: p.enter('HIT')
            if p.state!='HIT' and (not 0<=p.x<=WORLD_WIDTH or not BALANCE['ground']<=p.y<=560):
                p.enter('DESPAWN')
        self.projectiles=[p for p in self.projectiles if p.state not in ('HIT','DESPAWN')]
