"""Exercise the running local demo, without browser automation or external services."""
import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8016'
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def get():
    with client.open(BASE + '/api/state', timeout=10) as response:
        return json.load(response)


def act(state, action, **fields):
    request = urllib.request.Request(BASE + '/api/action',
        data=json.dumps(dict(action=action, **fields)).encode(),
        headers={'Content-Type': 'application/json', 'X-CSRF-Token': state['csrf']})
    with client.open(request, timeout=10) as response:
        return json.load(response)


def wait_stage(plot, stage):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        state = get()
        if state['plots'][plot]['plant']['stage'] == stage:
            return state
        time.sleep(0.2)
    raise AssertionError('Plant stage did not advance on server time')


with client.open(BASE + '/', timeout=10) as response:
    assert response.status == 200
    assert 'Nông trại của bạn' in response.read().decode()
state = get()
assert len(state['plots']) == 16 and sum(p['unlocked'] for p in state['plots']) == 7
initial_money, initial_coins = state['wallet'], state['coins']
state = act(state, 'buy', seed='carrot:money', quantity=1, request_id='http-money-purchase')
assert state['wallet'] == initial_money - 5000
state = act(state, 'buy', seed='carrot:money', quantity=1, request_id='http-money-purchase')
assert state['wallet'] == initial_money - 5000 and state['seeds']['carrot:money'] == 1
state = act(state, 'plant', plot=0, seed='carrot:money')
state = act(state, 'water', plot=0)
assert state['plots'][0]['plant']['needs_water'] is False
state = act(state, 'speed', speed=3600)
state = wait_stage(0, 1)
state = act(state, 'water', plot=0)
state = wait_stage(0, 2)
state = act(state, 'harvest', plot=0)
state = act(state, 'sell', produce=state['produce'][0]['id'])
assert state['wallet'] == initial_money + 100
state = act(state, 'plant', plot=1, seed='strawberry:voucher')
state = act(state, 'water', plot=1)
state = wait_stage(1, 1)
state = act(state, 'water', plot=1)
state = wait_stage(1, 2)
state = act(state, 'harvest', plot=1)
assert state['vouchers'][0]['category'] == 'Tản nhiệt'
state = act(state, 'plant', plot=2, seed='carrot:coin')
state = act(state, 'water', plot=2)
state = wait_stage(2, 1)
state = act(state, 'water', plot=2)
state = wait_stage(2, 2)
state = act(state, 'harvest', plot=2)
assert state['coins'] == initial_coins + 420
state = act(state, 'unlock', plot=10)
assert state['coins'] == initial_coins - 80
state = act(state, 'demo_order')
state = act(state, 'claim', task='order')
assert state['wallet'] == initial_money - 19900
assert state['seeds']['sunflower:voucher'] == 2
state = act(state, 'speed', speed=1)
assert get()['clock']['speed'] == 1
assert len(get()['produce']) == 3
state = act(state, 'demo_add', currency='wallet', amount=100000)
assert state['wallet'] == initial_money + 80100
state = act(state, 'demo_add', currency='coins', amount=5000)
assert state['coins'] == initial_coins + 4920
state = act(state, 'plant', plot=0, seed='carrot:coin')
state = act(state, 'demo_grow', plot=0)
assert state['plots'][0]['plant']['stage'] == 2
assert state['plots'][0]['plant']['needs_water'] is False
assert len(state['produce']) == 3
assert get()['wallet'] == initial_money + 80100
state = act(state, 'plant', plot=1, seed='grape:coin')
state = act(state, 'harvest_all', request_id='http-harvest-all')
assert state['plots'][0]['plant'] is None
assert state['plots'][1]['plant']['stage'] == 0
assert len(state['produce']) == 4
state = act(state, 'buy', seed='carrot:coin', quantity=3)
state = act(state, 'plant_many', seed='carrot:coin', plots=[0, 1, 2, 3, 15], request_id='http-batch-plant')
assert state['seeds']['carrot:coin'] == 0
assert [state['plots'][i]['plant']['crop'] for i in [0, 2, 3]] == ['carrot', 'carrot', 'carrot']
assert state['plots'][1]['plant']['crop'] == 'grape'
assert state['plots'][15]['plant'] is None
assert act(state, 'plant_many', seed='carrot:coin', plots=[0, 1, 2, 3, 15], request_id='http-batch-plant')['seeds']['carrot:coin'] == 0
assert state['coins'] == initial_coins + 4440
state = act(state, 'water', plot=1)
water_count = state['daily']['counts']['water']
state = act(state, 'water_many', plots=[0, 1, 2, 3, 0, 15], request_id='http-water-sweep')
assert all(not state['plots'][i]['plant']['needs_water'] for i in [0, 1, 2, 3])
assert state['daily']['counts']['water'] == water_count + 3
assert act(state, 'water_many', plots=[0, 1, 2, 3, 0, 15], request_id='http-water-sweep')['daily']['counts']['water'] == water_count + 3
state = act(state, 'harvest_all', request_id='http-harvest-all')
assert len(state['produce']) == 4
try:
    client.open(urllib.request.Request(BASE + '/api/action', data=b'{"action":"demo_order"}',
                headers={'Content-Type': 'application/json'}), timeout=10)
    raise AssertionError('Missing CSRF token was accepted')
except urllib.error.HTTPError as error:
    assert error.code == 403
print('PASS: HTTP lifecycle, batch planting/watering/retry, harvest all, test controls and CSRF')
