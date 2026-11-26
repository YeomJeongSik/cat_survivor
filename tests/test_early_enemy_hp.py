import math
import unittest
from game.difficulty import SETTINGS,difficulty_at,monster_stats
from game.model import World,Enemy


class EarlyEnemyHPTests(unittest.TestCase):
    def test_highest_starting_hp_takes_two_base_baby_howls(self):
        expected={'squirrel':(.8,2),'snake':(.64,2),'magpie':(.48,2),'bee':(.32,1)}
        for species,(hp,hits) in expected.items():
            with self.subTest(species=species):
                w=World(character_id='baby')
                w.next_spawn_at=w.next_bandage_at=math.inf
                w.items=[];w.spawn_food=lambda count:None
                w.update_enemy=lambda enemy,dt:None
                w.cat.invincible=100
                e=Enemy(w.cat.x+50,w.cat.y+26,species=species,
                        state='POP_UP' if species=='snake' else 'IDLE',spawn_grace=0,
                        **monster_stats(species,difficulty_at(0)))
                w.enemies=[e]
                self.assertAlmostEqual(e.max_hp,hp)
                self.assertAlmostEqual(w.attack_damage(),.4)
                self.assertEqual(w.stats['interval'],2)
                self.assertEqual(w.stats['radius'],120)
                w.update(w.stats['interval'])
                self.assertEqual(e.alive,hits>1)
                if hits>1:
                    self.assertAlmostEqual(e.hp,hp-.4)
                    w.update(w.stats['interval'])
                self.assertEqual(e.hp,0)
                self.assertEqual(w.run_kills[species],1)
                self.assertEqual(w.pickups,0)

    def test_base_hp_preserves_species_proportions(self):
        highest=SETTINGS['monsters']['squirrel']['hp']
        for species,ratio in {'bee':.4,'magpie':.6,'snake':.8,'squirrel':1.}.items():
            self.assertAlmostEqual(SETTINGS['monsters'][species]['hp']/highest,ratio)


if __name__=='__main__':unittest.main()
