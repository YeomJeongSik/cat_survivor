import math
import unittest
from unittest.mock import patch

from game.characters import CHARACTERS
from game.equipment import RULES,DEFINITIONS,bonuses,stat_value,stat_text
from game.model import World,Enemy,Item,BALANCE


def equipped(kind,rarity='common',**growth):
    item=dict(id='gear',definition=kind+'_'+rarity,enhancement=0,stacks=0,locked=False)
    item.update(growth)
    profile=dict(items=[item],equipment_slots=['gear',None,None],unlocked_slots=1)
    w=World(bonuses=bonuses(profile),skills={'unlock':1})
    w.next_spawn_at=math.inf
    w.items=[]
    w.update_enemy=lambda e,dt:None
    return w


def enemy(w,hp=1):
    return Enemy(w.cat.x+100,w.cat.y+26,species='bee',max_hp=hp,spawn_grace=0)


class EquipmentTraitTests(unittest.TestCase):
    def test_all_twenty_traits_are_unique_and_keep_every_saved_definition(self):
        self.assertEqual(len(set(t['stat'] for t in RULES['types'].values())),20)
        self.assertEqual(len(DEFINITIONS),80)
        for kind in RULES['types']:
            w=equipped(kind)
            self.assertEqual([k for k,v in w.bonuses.items() if v],[RULES['types'][kind]['stat']])

    def test_integer_effects_have_four_rarity_tiers_and_never_become_fractional(self):
        for kind in ('wing_pin','leaf_cape','roller_skates','magic_book'):
            self.assertEqual([stat_value(dict(definition=kind+'_'+r,enhancement=0,stacks=0)) for r in RULES['rarities']],[1,2,3,4])
            item=dict(definition=kind+'_legendary',enhancement=10,stacks=10)
            self.assertEqual(stat_value(item),6)
            self.assertNotIn('%',stat_text(item))

    def test_attack_and_critical_traits_change_real_damage(self):
        w=equipped('bell');e=enemy(w,10)
        hp=e.hp
        w.hit_enemy(e,w.attack_damage())
        self.assertAlmostEqual(e.hp,hp-.5*1.08)
        for kind in ('fish_charm','paw_glove'):
            w=equipped(kind);e=enemy(w,10)
            hp=e.hp
            with patch.object(w.rng,'random',return_value=0):
                if kind=='paw_glove':w.stats['crit']=1
                w.hit_enemy(e,1)
            self.assertAlmostEqual(e.hp,hp-(1.5 if kind=='fish_charm' else 1.65))

    def test_bonuses_accumulate_on_both_churu_and_kills_without_fractional_saved_gold(self):
        for kind,field in (('star_pendant','exp'),('lucky_coin','gold')):
            w=equipped(kind)
            for _ in range(25):w.collect_churu()
            raw=50 if field=='exp' else 25
            self.assertEqual(getattr(w,'run_'+field),int(raw*1.08))
            w.hit_enemy(enemy(w),2,critical=False)
            self.assertIs(type(w.run_gold),int)
            self.assertIs(type(w.run_exp),int)
            self.assertGreater(getattr(w,'run_'+field),raw)

    def test_kill_heal_requires_the_displayed_number_of_actual_kills(self):
        w=equipped('moon_badge');w.cat.hp=1
        for _ in range(19):w.hit_enemy(enemy(w),2)
        self.assertEqual(w.cat.hp,1)
        w.hit_enemy(enemy(w),2)
        self.assertEqual(w.cat.hp,2)
        w.hit_enemy(enemy(w,10),1)
        self.assertEqual(w.kill_heal_count,0)

    def test_movement_jump_height_and_charge_limits(self):
        base=World(skills={'unlock':1})
        w=equipped('boots');w.update_cat(.01,{'right'})
        self.assertAlmostEqual(w.cat.vx,BALANCE['move_speed']*1.04)
        w=equipped('sneakers');w.dash({'right'});w.update_cat(.01,{'right'})
        self.assertAlmostEqual(w.cat.vx,BALANCE['dash_speed']*1.08)
        w=equipped('wind_scarf');w.jump()
        self.assertAlmostEqual(w.cat.vy**2/BALANCE['jump_speed']**2,1.08)
        for kind,field,original in (('wing_pin','jumps',base.stats['jumps']),('leaf_cape','hp',base.max_hp),('roller_skates','dashes',base.dash_max)):
            self.assertEqual(equipped(kind).stats[field],original+1)
        w=equipped('ribbon')
        self.assertAlmostEqual(w.dash_cooldown,base.dash_cooldown*.98)

    def test_cooldown_reductions_work_for_manual_and_automatic_characters(self):
        for key in CHARACTERS:
            base=World(character_id=key,skills={'unlock':1})
            basic=World(character_id=key,skills={'unlock':1},bonuses={'basic_reduction':.2})
            special=World(character_id=key,skills={'unlock':1},bonuses={'special_reduction':.2})
            self.assertAlmostEqual(basic.stats['basic_cooldown'],base.stats['basic_cooldown']*.8)
            self.assertAlmostEqual(special.stats['special_cooldown'],base.stats['special_cooldown']*.8)
            if key=='baby':self.assertAlmostEqual(basic.stats['interval'],base.stats['interval']*.8)

    def test_free_attack_preserves_manual_readiness(self):
        for key in ('nabi','black','ninja'):
            w=World(character_id=key,bonuses={'free_attack':.5})
            with patch.object(w.rng,'random',return_value=0):w.shoot()
            self.assertEqual((w.cat.ammo,w.cat.ammo_cd),(1,0))
            with patch.object(w.rng,'random',return_value=.9):
                if key=='ninja':w.volley_left=0
                w.shoot()
            self.assertEqual(w.cat.ammo,0)

    def test_free_attack_skips_automatic_attack_wait(self):
        w=World(character_id='baby',bonuses={'free_attack':.5})
        w.howl_progress=w.stats['interval']-.001
        with patch.object(w.rng,'random',return_value=0):w.update_combat(.01)
        self.assertEqual(w.howl_progress,w.stats['interval'])
        with patch.object(w.rng,'random',return_value=.9):w.update_combat(.01)
        self.assertLess(w.howl_progress,.02)
        w=World(character_id='witch',bonuses={'free_attack':.5})
        x=w.cat.x+w.stats['radius'];y=w.cat.y+26
        e=Enemy(x,y,species='squirrel',max_hp=10)
        w.enemies=[e]
        with patch.object(w.rng,'random',return_value=0):w.update_combat(0)
        hp=e.hp
        with patch.object(w.rng,'random',return_value=0):w.update_combat(0)
        self.assertLess(e.hp,hp)

    def test_book_stores_specials_recovers_sequentially_and_respects_unlock(self):
        for key in CHARACTERS:
            w=World(character_id=key,skills={'unlock':1},bonuses={'extra_specials':2})
            self.assertEqual(w.cat.pierce_charges,3)
            w.shoot(True);cooldown=w.cat.special_cd
            # End an ongoing animation/buff before the next deliberate use.
            w.lunge=None;w.buff_start=None;w.busy_until=0
            w.recover_attack_cooldowns(.1)
            w.shoot(True)
            self.assertEqual(w.cat.pierce_charges,1)
            self.assertAlmostEqual(w.cat.special_cd,cooldown-.1)
            w.recover_attack_cooldowns(w.cat.special_cd+.01)
            self.assertEqual(w.cat.pierce_charges,2)
            w.recover_attack_cooldowns(100)
            self.assertEqual((w.cat.pierce_charges,w.cat.special_cd),(3,0))
        locked=World(bonuses={'extra_specials':4})
        locked.recover_attack_cooldowns(100)
        self.assertEqual(locked.cat.pierce_charges,0)

    def test_pickup_radius_affects_churu_and_bandage_but_not_spawn_warning(self):
        for kind in ('churu','bandage'):
            w=equipped('moon_bracelet');w.cat.hp=1
            w.items=[Item(w.cat.x+40,w.cat.y+18,kind=kind)]
            w.update(.001)
            self.assertFalse(w.items)
            self.assertEqual(w.pickups,1 if kind=='churu' else 0)
            self.assertEqual(w.cat.hp,1 if kind=='churu' else 2)
        w=equipped('moon_bracelet')
        w.items=[Item(w.cat.x,w.cat.y+18,kind='bandage',state='PRE_SPAWN_WARNING')]
        w.update(.001)
        self.assertEqual(len(w.items),1)

    def test_hurt_and_dash_protection_extensions_match_damage_immunity(self):
        w=equipped('cloud_socks')
        e=Enemy(w.cat.x,w.cat.y+24,species='bee',spawn_grace=0)
        w.enemies=[e];w.update(.001)
        self.assertAlmostEqual(w.cat.invincible,BALANCE['invincible_seconds']+.1)
        w=equipped('ninja_scroll');w.dash({'right'})
        self.assertAlmostEqual(w.protection_left,BALANCE['dash_duration']+BALANCE['dash_invincible_tail']+.05)
        w.update(.31)
        self.assertGreater(w.protection_left,0)
        w.update(.05)
        self.assertEqual(w.protection_left,0)

    def test_shield_blinks_only_in_final_tenth_and_uses_longest_protection(self):
        w=World()
        for remaining in (.101,.5,1):
            w.cat.invincible=remaining
            self.assertEqual(w.shield_opacity,1)
        for remaining,opacity in ((.1,.2),(.075,1),(.05,.2),(.025,1),(0,0)):
            w.cat.invincible=remaining
            self.assertEqual(w.shield_opacity,opacity)
        w.cat.invincible=.05;w.cat.dash_guard=.3
        self.assertEqual(w.shield_opacity,1)
        w.pause();left=w.protection_left;w.update(5)
        self.assertEqual(w.protection_left,left)
        w=World(character_id='ninja',skills={'unlock':1})
        w.shoot(True)
        self.assertAlmostEqual(w.protection_left,.12)
        w.cat.hp=0;w.begin_death()
        self.assertEqual(w.shield_opacity,0)


if __name__=='__main__':unittest.main()
