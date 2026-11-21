import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from game.rewards import initial_character,level_cost
from game.storage import Store
from game.transactions import SHOP
from game.lobby import POTION_BAR
from test_rewards import headless_app


class ShopTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.folder.cleanup)
        self.store=Store(self.folder.name)
        self.store.profile['gold']=5000

    def test_potion_applies_50_exp_to_selected_cat_once_and_survives_reopen(self):
        self.store.profile['characters']['black']=initial_character()
        self.store.select_character('black')
        args={'character_id':'black'}
        first=self.store.transact('buy_exp_potion',args,'potion')
        self.assertEqual((first['exp'],first['cost']),(50,75))
        self.assertEqual(self.store.transact('buy_exp_potion',args,'potion'),first)
        loaded=Store(self.folder.name)
        self.assertEqual(loaded.profile['gold'],4925)
        self.assertEqual(loaded.profile['characters']['black']['exp'],50)
        self.assertEqual(loaded.profile['characters']['nabi']['exp'],0)
        self.assertFalse(loaded.profile['items'])

    def test_potion_levels_up_awards_points_and_handles_final_level_overflow(self):
        character=self.store.profile['characters']['nabi']
        character['exp']=80
        self.store.transact('buy_exp_potion',{'character_id':'nabi'},'level-up')
        character=self.store.profile['characters']['nabi']
        self.assertEqual((character['level'],character['exp'],character['skill_points']),(2,30,2))
        character.update(level=49,exp=level_cost(49)-10,skill_points=96)
        before=self.store.profile['gold']
        result=self.store.transact('buy_exp_potion',{'character_id':'nabi'},'max')
        self.assertEqual((result['exp'],result['converted_gold']),(10,20))
        self.assertEqual(self.store.profile['gold'],before-SHOP['exp_potion']['price']+20)
        self.assertEqual(self.store.profile['characters']['nabi']['skill_points'],100)

    def test_multiple_potions_are_one_atomic_purchase_and_legacy_default_is_one(self):
        result=self.store.transact('buy_exp_potion',{'character_id':'nabi','count':3},'three')
        self.assertEqual((result['count'],result['cost'],result['exp']),(3,225,150))
        self.store.transact('buy_exp_potion',{'character_id':'nabi','count':3},'three')
        loaded=Store(self.folder.name)
        self.assertEqual(loaded.profile['gold'],4775)
        character=loaded.profile['characters']['nabi']
        self.assertEqual((character['level'],character['exp'],character['skill_points']),(2,50,2))
        single=loaded.transact('buy_exp_potion',{'character_id':'nabi'},'legacy-single')
        self.assertEqual(single['count'],1)

    def test_invalid_or_unaffordable_quantities_do_not_charge_or_create_journal(self):
        for index,count in enumerate((0,-1,True,1.5,'2',None,[],67)):
            before=copy.deepcopy(self.store.profile)
            with self.assertRaises(ValueError):
                self.store.transact('buy_exp_potion',{'character_id':'nabi','count':count},f'invalid-{index}')
            self.assertEqual(self.store.profile,before)
            self.assertFalse(self.store.pending)

    def test_fixed_length_slider_maps_zero_middle_max_and_cancel_never_purchases(self):
        app=headless_app(self.store,None);app.enter_lobby();app.lobby.open(app,'shop')
        left,y,right=POTION_BAR
        self.assertEqual(right-left,400)
        for gold in (0,74,75,300,75000):
            self.store.profile['gold']=gold
            before=copy.deepcopy(self.store.profile)
            app.lobby.action(app,('buy_exp_potion',))
            self.assertEqual(app.lobby.potion_order['count'],0)
            for x,expected in ((left-50,0),((left+right)/2,int((gold//75)*.5+.5)),(right+50,gold//75)):
                app.dragging=('potion_count',left);app.change_volume(x)
                self.assertEqual(app.lobby.potion_order['count'],expected)
            app.lobby.action(app,('potion_cancel',))
            self.assertIsNone(app.dragging)
            self.assertIsNone(app.lobby.potion_order)
            self.assertEqual(self.store.profile,before)

    def test_quantity_confirmation_passes_selected_count_and_zero_cannot_purchase(self):
        app=headless_app(self.store,None);app.enter_lobby();app.lobby.open(app,'shop')
        app.lobby.action(app,('buy_exp_potion',))
        app.lobby.action(app,('potion_buy',))
        self.assertFalse(self.store.profile['transactions'])
        app.lobby.action(app,('potion_step',1));app.lobby.action(app,('potion_step',1))
        app.lobby.action(app,('potion_buy',))
        self.assertIsNone(app.lobby.potion_order)
        self.assertIsNone(app.lobby.confirm)
        self.assertEqual(self.store.profile['gold'],4850)
        self.assertEqual(self.store.profile['characters']['nabi']['level'],2)
        app.audio.play.assert_called_once_with('unlock')

    def test_unaffordable_max_level_and_nonselected_target_never_charge(self):
        for gold,level,key in ((74,1,'nabi'),(5000,50,'nabi'),(5000,1,'black')):
            self.store.profile['gold']=gold
            self.store.profile['characters']['nabi'].update(level=level,exp=0)
            before=copy.deepcopy(self.store.profile)
            with self.assertRaises(ValueError):self.store.transact('buy_exp_potion',{'character_id':key},f'bad-{gold}-{level}-{key}')
            self.assertEqual(self.store.profile,before)
            self.assertFalse(self.store.pending)

    def test_failed_potion_save_recovers_without_double_charging(self):
        self.store.save_profile()
        before=copy.deepcopy(self.store.profile)
        write=self.store.write
        def fail(name,value):
            if name=='profile.json':raise OSError('disk full')
            write(name,value)
        with patch.object(self.store,'write',side_effect=fail):
            with self.assertRaises(OSError):self.store.transact('buy_exp_potion',{'character_id':'nabi','count':3},'retry')
        self.assertEqual(self.store.profile,before)
        loaded=Store(self.folder.name)
        loaded.transact('buy_exp_potion',{'character_id':'nabi','count':3},'retry')
        loaded.transact('buy_exp_potion',{'character_id':'nabi','count':3},'retry')
        self.assertEqual(loaded.profile['gold'],4775)
        self.assertEqual(loaded.profile['characters']['nabi']['exp'],50)
        self.assertEqual(loaded.profile['characters']['nabi']['level'],2)

    def test_buy_cat_then_no_or_yes_and_selection_failure_does_not_buy_again(self):
        app=headless_app(self.store,None);app.enter_lobby();app.lobby.open(app,'shop')
        app.lobby.action(app,('buy_character','black'))
        self.assertIsNone(app.lobby.confirm)
        self.assertEqual(app.lobby.purchase_offer,'black')
        self.assertEqual(self.store.profile['selected_character_id'],'nabi')
        app.lobby.action(app,('decline_purchased',))
        self.assertIsNone(app.lobby.purchase_offer)
        self.assertEqual(self.store.profile['selected_character_id'],'nabi')
        app.lobby.action(app,('buy_character','witch'))
        paid=self.store.profile['gold']
        with patch.object(self.store,'write',side_effect=OSError('disk full')):
            app.lobby.action(app,('equip_purchased',))
        self.assertEqual(app.lobby.purchase_offer,'witch')
        self.assertEqual(self.store.profile['selected_character_id'],'nabi')
        self.assertEqual(self.store.profile['gold'],paid)
        app.lobby.action(app,('equip_purchased',))
        self.assertIsNone(app.lobby.purchase_offer)
        self.assertEqual(Store(self.folder.name).profile['selected_character_id'],'witch')
        self.assertEqual(self.store.profile['gold'],paid)


if __name__=='__main__':unittest.main()
