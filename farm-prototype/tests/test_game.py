import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from game import Farm, GameError


class FarmTests(unittest.TestCase):
    def setUp(self):
        temp_root = Path(__file__).parent / '.tmp'
        temp_root.mkdir(exist_ok=True)
        self.folder = tempfile.TemporaryDirectory(dir=temp_root)
        self.addCleanup(self.folder.cleanup)
        self.clock = 1800000000.0
        self.farm = Farm(Path(self.folder.name) / 'test.db', now=lambda: self.clock)

    def act(self, action, **fields):
        return self.farm.act('alice', action, **fields)

    def grow(self, plot=3):
        self.act('plant', plot=plot, seed='carrot:coin')
        self.act('water', plot=plot)
        self.clock += 3601
        self.act('water', plot=plot)
        self.clock += 3601
        return self.farm.state('alice')

    def test_new_player_can_plant_in_seven_open_plots_only(self):
        state = self.farm.state('alice')
        self.assertEqual(len(state['plots']), 16)
        self.assertEqual(sum(p['unlocked'] for p in state['plots']), 7)
        with self.assertRaises(GameError):
            self.act('plant', plot=15, seed='carrot:coin')
        self.assertEqual(self.act('plant', plot=3, seed='carrot:coin')['seeds']['carrot:coin'], 1)

    def test_purchase_is_atomic_and_retry_does_not_charge_twice(self):
        self.act('buy', seed='carrot:money', quantity=2, request_id='purchase-1')
        state = self.act('buy', seed='carrot:money', quantity=2, request_id='purchase-1')
        self.assertEqual(state['wallet'], 240000)
        self.assertEqual(state['seeds']['carrot:money'], 2)
        self.assertEqual(state['stock']['remaining'], 298)
        with self.assertRaises(GameError):
            self.act('buy', seed='grape:money', quantity=100)
        self.assertEqual(self.farm.state('alice')['wallet'], 240000)

    def test_coin_purchase_never_debits_wallet(self):
        state = self.act('buy', seed='carrot:coin', quantity=2)
        self.assertEqual(state['wallet'], 250000)
        self.assertEqual(state['coins'], 11900)

    def test_can_buy_sixteen_seeds_once_without_exceeding_limits(self):
        state = self.act('buy', seed='carrot:coin', quantity=16)
        self.assertEqual(state['purchase_limit'], 16)
        self.assertEqual(state['seeds']['carrot:coin'], 18)
        self.assertEqual(state['coins'], 7700)
        with self.assertRaises(GameError):
            self.act('buy', seed='carrot:coin', quantity=17)
        state = self.act('buy', seed='carrot:money', quantity=16)
        self.assertEqual(state['seeds']['carrot:money'], 16)
        self.assertEqual(state['wallet'], 170000)
        self.assertEqual(state['stock']['remaining'], 284)
        self.assertEqual(state['stock']['personal_remaining'], 0)
        with self.assertRaises(GameError):
            self.act('buy', seed='carrot:money', quantity=1)
        self.assertEqual(self.farm.state('alice')['stock']['remaining'], 284)

    def test_growth_pauses_until_watered_and_survives_reload(self):
        self.act('plant', plot=3, seed='carrot:coin')
        self.clock += 100000
        self.assertEqual(self.farm.state('alice')['plots'][3]['plant']['stage'], 0)
        self.act('water', plot=3)
        self.clock += 3601
        plant = self.farm.state('alice')['plots'][3]['plant']
        self.assertEqual(plant['stage'], 1)
        self.assertTrue(plant['needs_water'])
        self.clock += 100000
        self.assertEqual(self.farm.state('alice')['plots'][3]['plant']['stage'], 1)
        self.act('water', plot=3)
        self.clock += 3601
        reloaded = Farm(Path(self.folder.name) / 'test.db', now=lambda: self.clock)
        self.assertEqual(reloaded.state('alice')['plots'][3]['plant']['stage'], 2)

    def test_coin_harvest_records_crop_and_rewards_once(self):
        self.grow()
        before = self.farm.state('alice')['coins']
        state = self.act('harvest', plot=3)
        self.assertEqual(state['coins'], before + 420)
        self.assertEqual(state['produce'][0]['kind'], 'coin')
        with self.assertRaises(GameError):
            self.act('harvest', plot=3)

    def test_money_crop_is_sold_once_after_harvest(self):
        self.act('buy', seed='carrot:money', quantity=1)
        self.act('plant', plot=3, seed='carrot:money')
        self.act('water', plot=3)
        self.clock += 3601
        self.act('water', plot=3)
        self.clock += 3601
        crop = self.act('harvest', plot=3)['produce'][0]
        state = self.act('sell', produce=crop['id'])
        self.assertEqual(state['wallet'], 250100)
        with self.assertRaises(GameError):
            self.act('sell', produce=crop['id'])

    def test_voucher_harvest_issues_voucher_without_money(self):
        self.act('plant', plot=3, seed='strawberry:voucher')
        self.act('water', plot=3)
        self.clock += 14401
        self.act('water', plot=3)
        self.clock += 14401
        state = self.act('harvest', plot=3)
        self.assertEqual(state['wallet'], 250000)
        self.assertEqual(len(state['vouchers']), 1)
        self.assertEqual(state['vouchers'][0]['category'], 'Tản nhiệt')

    def test_unlock_cost_increases_and_player_data_is_isolated(self):
        self.assertEqual(self.act('unlock', plot=7)['coins'], 12000)
        self.assertEqual(self.act('unlock', plot=8)['coins'], 11250)
        self.assertEqual(sum(p['unlocked'] for p in self.farm.state('bob')['plots']), 7)

    def test_global_daily_stock_does_not_oversell_under_concurrency(self):
        def buy(account):
            try:
                self.farm.act(account, 'buy', seed='carrot:money', quantity=10)
                return 10
            except GameError:
                return 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(buy, [f'user-{i}' for i in range(32)]))
        self.assertEqual(sum(results), 300)
        self.assertEqual(self.farm.state('alice')['stock']['remaining'], 0)
        self.clock += 86400
        self.assertEqual(self.farm.state('alice')['stock']['remaining'], 300)

    def test_daily_quests_reject_early_claims_and_reward_only_once(self):
        with self.assertRaises(GameError):
            self.act('claim', task='order')
        self.act('demo_order')
        state = self.act('claim', task='order')
        self.assertEqual(state['wallet'], 230000)
        self.assertEqual(state['seeds']['sunflower:voucher'], 2)
        with self.assertRaises(GameError):
            self.act('claim', task='order')
        self.clock += 86400
        self.assertFalse(self.farm.state('alice')['tasks'][3]['claimed'])

    def test_ad_requires_server_elapsed_time(self):
        self.act('ad_start')
        with self.assertRaises(GameError):
            self.act('ad_complete')
        self.clock += 5
        self.act('ad_complete')
        self.assertEqual(self.act('claim', task='ad')['coins'], 12600)

    def test_speed_switch_keeps_accumulated_progress_and_does_not_skip_watering(self):
        self.act('plant', plot=3, seed='carrot:coin')
        self.act('water', plot=3)
        self.clock += 100
        self.act('speed', speed=3600)
        self.clock += 1
        plant = self.farm.state('alice')['plots'][3]['plant']
        self.assertEqual(plant['stage'], 1)
        self.assertTrue(plant['needs_water'])
        self.act('speed', speed=1)
        self.clock += 10000
        self.assertEqual(self.farm.state('alice')['plots'][3]['plant']['stage'], 1)

    def test_rejects_invalid_quantities_and_plot_indices(self):
        for quantity in [0, -1, 1.5, True, '2']:
            with self.assertRaises(GameError):
                self.act('buy', seed='carrot:coin', quantity=quantity)
        with self.assertRaises(GameError):
            self.act('water', plot=-1)

    def test_demo_topup_updates_only_requested_balance_and_deduplicates_retry(self):
        state = self.act('demo_add', currency='wallet', amount=100000, request_id='topup-1')
        self.assertEqual(state['wallet'], 350000)
        self.assertEqual(state['coins'], 12500)
        state = self.act('demo_add', currency='wallet', amount=100000, request_id='topup-1')
        self.assertEqual(state['wallet'], 350000)
        state = self.act('demo_add', currency='coins', amount=5000)
        self.assertEqual(state['coins'], 17500)
        self.assertEqual(state['wallet'], 350000)
        self.assertEqual(self.farm.state('bob')['wallet'], 250000)
        self.assertEqual(state['stock']['remaining'], 300)

    def test_demo_topup_rejects_invalid_amounts_without_changing_balance(self):
        for amount in [0, -1, 1.5, True, '5000', 1000000001]:
            with self.assertRaises(GameError):
                self.act('demo_add', currency='wallet', amount=amount)
        with self.assertRaises(GameError):
            self.act('demo_add', currency='produce', amount=100)
        self.assertEqual(self.farm.state('alice')['wallet'], 250000)

    def test_demo_grow_selected_plant_is_ready_without_granting_rewards(self):
        self.act('plant', plot=0, seed='carrot:coin')
        self.act('plant', plot=1, seed='watermelon:money')
        state = self.act('demo_grow', plot=0)
        plant = state['plots'][0]['plant']
        self.assertEqual(plant['stage'], 2)
        self.assertFalse(plant['needs_water'])
        self.assertEqual(state['plots'][1]['plant']['stage'], 0)
        self.assertEqual(state['coins'], 12500)
        self.assertEqual(state['produce'], [])
        self.assertEqual(state['daily']['counts'], {})
        self.assertEqual(self.act('harvest', plot=0)['coins'], 12920)
        with self.assertRaises(GameError):
            self.act('demo_grow', plot=15)

    def test_demo_grow_all_skips_empty_plots_and_preserves_account_clock(self):
        self.act('plant', plot=0, seed='carrot:coin')
        self.act('water', plot=0)
        self.clock += 3601
        self.act('plant', plot=1, seed='strawberry:voucher')
        state = self.act('demo_grow')
        self.assertEqual([p['plant']['stage'] for p in state['plots'] if p['plant']], [2, 2])
        self.assertEqual(state['clock']['speed'], 1)
        self.assertEqual(state['vouchers'], [])
        state = self.act('harvest', plot=1)
        self.assertEqual(len(state['vouchers']), 1)

    def test_harvest_all_rewards_mature_crops_once_and_leaves_young_plants(self):
        self.act('plant', plot=0, seed='carrot:coin')
        self.act('plant', plot=1, seed='strawberry:voucher')
        self.act('plant', plot=2, seed='watermelon:money')
        self.act('demo_grow')
        self.act('plant', plot=3, seed='grape:coin')
        state = self.act('harvest_all', request_id='harvest-garden-1')
        self.assertEqual(state['coins'], 12920)
        self.assertEqual(state['wallet'], 250000)
        self.assertEqual(len(state['vouchers']), 1)
        self.assertEqual(len(state['produce']), 3)
        self.assertEqual(state['daily']['counts']['harvest'], 3)
        self.assertTrue(all(state['plots'][i]['plant'] is None for i in [0, 1, 2]))
        self.assertEqual(state['plots'][3]['plant']['stage'], 0)
        state = self.act('harvest_all', request_id='harvest-garden-1')
        self.assertEqual(state['coins'], 12920)
        self.assertEqual(len(state['produce']), 3)
        self.assertFalse(next(p for p in state['produce'] if p['kind'] == 'money')['sold'])

    def test_harvest_all_rejects_empty_garden_without_changing_balances(self):
        with self.assertRaises(GameError):
            self.act('harvest_all')
        self.assertEqual(self.farm.state('alice')['coins'], 12500)

    def test_batch_plant_skips_unusable_plots_and_stops_at_owned_seed_count(self):
        self.act('plant', plot=2, seed='grape:coin')
        state = self.act('plant_many', seed='carrot:coin', plots=[0, 2, 15, 1, 1, 3], request_id='plant-sweep')
        self.assertEqual(state['plots'][0]['plant']['crop'], 'carrot')
        self.assertEqual(state['plots'][1]['plant']['crop'], 'carrot')
        self.assertEqual(state['plots'][2]['plant']['crop'], 'grape')
        self.assertIsNone(state['plots'][3]['plant'])
        self.assertIsNone(state['plots'][15]['plant'])
        self.assertEqual(state['seeds']['carrot:coin'], 0)
        self.assertEqual(state['wallet'], 250000)
        self.assertEqual(state['coins'], 12500)
        self.assertTrue(state['plots'][0]['plant']['needs_water'])
        retry = self.act('plant_many', seed='carrot:coin', plots=[0, 2, 15, 1, 1, 3], request_id='plant-sweep')
        self.assertEqual(retry['seeds']['carrot:coin'], 0)

    def test_batch_plant_validates_entire_request_before_consuming_seeds(self):
        for plots in [[], [0, -1], [0, 16], [0, True], [0, '1'], '0,1', [0] * 17]:
            with self.assertRaises(GameError):
                self.act('plant_many', seed='carrot:coin', plots=plots)
        state = self.farm.state('alice')
        self.assertIsNone(state['plots'][0]['plant'])
        self.assertEqual(state['seeds']['carrot:coin'], 2)

    def test_batch_plant_without_eligible_land_preserves_seeds(self):
        with self.assertRaises(GameError):
            self.act('plant_many', seed='carrot:coin', plots=[15])
        self.assertEqual(self.farm.state('alice')['seeds']['carrot:coin'], 2)

    def test_water_many_skips_wet_mature_and_empty_plots_and_counts_once(self):
        self.act('plant', plot=0, seed='carrot:coin')
        self.act('plant', plot=1, seed='carrot:coin')
        self.act('plant', plot=2, seed='strawberry:voucher')
        self.act('plant', plot=3, seed='grape:coin')
        self.act('water', plot=1)
        self.act('demo_grow', plot=2)
        state = self.act('water_many', plots=[0, 1, 2, 3, 0, 15], request_id='watering-sweep')
        self.assertFalse(state['plots'][0]['plant']['needs_water'])
        self.assertFalse(state['plots'][3]['plant']['needs_water'])
        self.assertEqual(state['plots'][2]['plant']['stage'], 2)
        self.assertEqual(state['daily']['counts']['water'], 3)
        self.assertEqual(state['wallet'], 250000)
        retry = self.act('water_many', plots=[0, 1, 2, 3, 0, 15], request_id='watering-sweep')
        self.assertEqual(retry['daily']['counts']['water'], 3)

    def test_water_many_validates_before_watering_and_rejects_empty_targets(self):
        self.act('plant', plot=0, seed='carrot:coin')
        for plots in [[], [0, -1], [0, True], [0, 16], [0] * 17]:
            with self.assertRaises(GameError):
                self.act('water_many', plots=plots)
        self.assertTrue(self.farm.state('alice')['plots'][0]['plant']['needs_water'])
        with self.assertRaises(GameError):
            self.act('water_many', plots=[1, 15])


if __name__ == '__main__':
    unittest.main()
