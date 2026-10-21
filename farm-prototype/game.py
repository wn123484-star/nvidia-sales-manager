"""Local demo economy. All prices and payouts are fictional; no payment provider."""
import copy
import json
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

VN = timezone(timedelta(hours=7))
PURCHASE_LIMIT = 16
DAILY_MONEY_LIMIT = 16
CROPS = [
    dict(id='watermelon', name='Dưa hấu', hours=12, coin_price=900, coin_reward=1080,
         money_price=18000, money_reward=18540,
         voucher=dict(label='Giảm 5%', category='Màn hình', minimum=500000, maximum=50000, percent=5)),
    dict(id='carrot', name='Cà rốt', hours=2, coin_price=300, coin_reward=420,
         money_price=5000, money_reward=5100,
         voucher=dict(label='Giảm 20.000 đ', category='Phụ kiện', minimum=200000, maximum=20000, percent=0)),
    dict(id='strawberry', name='Dâu tây', hours=8, coin_price=650, coin_reward=810,
         money_price=12000, money_reward=12360,
         voucher=dict(label='Giảm 5%', category='Tản nhiệt', minimum=300000, maximum=30000, percent=5)),
    dict(id='sunflower', name='Hoa hướng dương', hours=24, coin_price=1200, coin_reward=1440,
         money_price=13350, money_reward=13617,
         voucher=dict(label='Giảm 30.000 đ', category='Card đồ họa', minimum=1000000, maximum=30000, percent=0)),
    dict(id='grape', name='Nho tím', hours=48, coin_price=2000, coin_reward=2400,
         money_price=25000, money_reward=26000,
         voucher=dict(label='Giảm 7%', category='Card đồ họa', minimum=2000000, maximum=100000, percent=7)),
]
BY_ID = {crop['id']: crop for crop in CROPS}
TASKS = [
    dict(id='water', title='Chăm chút khu vườn', description='Tưới nước cho cây 3 lần', target=3, reward='150 xu', coins=150),
    dict(id='harvest', title='Mùa thu hoạch đầu tiên', description='Thu hoạch 2 cây trưởng thành', target=2, reward='250 xu', coins=250),
    dict(id='ad', title='Một phút cùng đối tác', description='Xem quảng cáo mô phỏng 5 giây', target=1, reward='100 xu', coins=100),
    dict(id='order', title='Mua sắm, nhận hạt mới', description='Hoàn thành đơn hàng mô phỏng 20.000 đ', target=1, reward='1 hạt hướng dương voucher', seed='sunflower:voucher'),
]


class GameError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise GameError(message)


class Farm:
    def __init__(self, path, now=time.time):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.now = now
        with self.database() as db:
            db.execute('CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, state TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS stock (day TEXT PRIMARY KEY, sold INTEGER NOT NULL)')

    @contextmanager
    def database(self):
        db = sqlite3.connect(self.path, timeout=15)
        try:
            with db:
                yield db
        finally:
            db.close()

    def day(self, now):
        return datetime.fromtimestamp(now, VN).strftime('%Y-%m-%d')

    def new_state(self, now):
        return dict(wallet=250000, coins=12500, plots=[dict(id=i, unlocked=i < 7, plant=None) for i in range(16)],
                    seeds={'carrot:coin': 2, 'watermelon:money': 1, 'sunflower:voucher': 1,
                           'grape:coin': 1, 'strawberry:voucher': 1},
                    produce=[], vouchers=[], history=[], purchases=[], orders=[],
                    clock=dict(anchor=now, value=now, speed=1),
                    daily=dict(day=self.day(now), counts={}, claimed=[], bought=0, ad_started=None),
                    requests=[], csrf=secrets.token_urlsafe(24))

    @staticmethod
    def logical_time(state, now):
        clock = state['clock']
        return clock['value'] + max(0, now - clock['anchor']) * clock['speed']

    def refresh(self, state, now):
        if state['daily']['day'] != self.day(now):
            state['daily'] = dict(day=self.day(now), counts={}, claimed=[], bought=0, ad_started=None)
        logical = self.logical_time(state, now)
        for plot in state['plots']:
            plant = plot['plant']
            if not plant or plant['stage'] == 2 or plant['needs_water']:
                continue
            elapsed = max(0, logical - plant['started'])
            plant['progress'] = min(1, elapsed / plant['stage_seconds'])
            if elapsed >= plant['stage_seconds']:
                plant['stage'] += 1
                plant['progress'] = 0 if plant['stage'] == 1 else 1
                plant['needs_water'] = plant['stage'] == 1
                plant['started'] = None

    def load(self, db, account, now):
        row = db.execute('SELECT state FROM accounts WHERE id = ?', (account,)).fetchone()
        state = json.loads(row[0]) if row else self.new_state(now)
        self.refresh(state, now)
        return state

    @staticmethod
    def save(db, account, state):
        db.execute('INSERT INTO accounts VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET state=excluded.state',
                   (account, json.dumps(state, ensure_ascii=False)))

    def view(self, db, state, now, notice=None):
        result = copy.deepcopy(state)
        row = db.execute('SELECT sold FROM stock WHERE day=?', (self.day(now),)).fetchone()
        result['stock'] = dict(limit=300, remaining=300 - (row[0] if row else 0),
                               personal_remaining=DAILY_MONEY_LIMIT - state['daily']['bought'], day=self.day(now))
        result['purchase_limit'] = PURCHASE_LIMIT
        result['catalog'] = CROPS
        result['tasks'] = [dict(task, progress=min(task['target'], state['daily']['counts'].get(task['id'], 0)),
                                claimed=task['id'] in state['daily']['claimed']) for task in TASKS]
        result['unlock_price'] = 500 + (sum(p['unlocked'] for p in state['plots']) - 7) * 250
        result['server_time'] = now
        result['logical_time'] = self.logical_time(state, now)
        result['notice'] = notice
        result.pop('requests', None)
        return result

    def state(self, account):
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            now = self.now()
            state = self.load(db, account, now)
            self.save(db, account, state)
            return self.view(db, state, now)

    def act(self, account, action, **fields):
        # ponytail: one SQLite transaction serializes this local prototype; normalize tables for production.
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            now = self.now()
            state = self.load(db, account, now)
            request = fields.get('request_id')
            if request:
                require(isinstance(request, str) and len(request) <= 128, 'Mã yêu cầu không hợp lệ.')
                if request in state['requests']:
                    return self.view(db, state, now, 'Thao tác này đã được xử lý.')
            notice = self.perform(db, state, now, action, fields)
            if request:
                state['requests'].append(request)
                state['requests'] = state['requests'][-500:]
            self.save(db, account, state)
            return self.view(db, state, now, notice)

    @staticmethod
    def seed(key):
        require(isinstance(key, str) and ':' in key, 'Hạt giống không hợp lệ.')
        crop, kind = key.split(':', 1)
        require(crop in BY_ID and kind in ['coin', 'money', 'voucher'], 'Hạt giống không hợp lệ.')
        return BY_ID[crop], kind

    @staticmethod
    def plot(state, index):
        require(type(index) is int and 0 <= index < 16, 'Ô đất không hợp lệ.')
        return state['plots'][index]

    @staticmethod
    def count(state, task):
        counts = state['daily']['counts']
        counts[task] = counts.get(task, 0) + 1

    @staticmethod
    def log(state, now, text):
        state['history'].insert(0, dict(at=now, text=text))
        state['history'] = state['history'][:80]

    def perform(self, db, state, now, action, fields):
        if action == 'buy':
            key = fields.get('seed')
            crop, kind = self.seed(key)
            require(kind != 'voucher', 'Hạt voucher được tặng từ đơn hàng và nhiệm vụ.')
            quantity = fields.get('quantity', 1)
            require(type(quantity) is int and 1 <= quantity <= PURCHASE_LIMIT,
                    f'Mỗi lần mua từ 1 đến {PURCHASE_LIMIT} hạt.')
            total = crop[f'{kind}_price'] * quantity
            balance = 'coins' if kind == 'coin' else 'wallet'
            require(state[balance] >= total, 'Không đủ xu.' if kind == 'coin' else 'Không đủ tiền trong ví mô phỏng.')
            if kind == 'money':
                require(state['daily']['bought'] + quantity <= DAILY_MONEY_LIMIT,
                        f'Mỗi tài khoản chỉ mua tối đa {DAILY_MONEY_LIMIT} hạt tiền/ngày.')
                day = self.day(now)
                db.execute('INSERT OR IGNORE INTO stock VALUES (?, 0)', (day,))
                sold = db.execute('SELECT sold FROM stock WHERE day=?', (day,)).fetchone()[0]
                require(sold + quantity <= 300, 'Hạt tiền đã hết hạn mức hôm nay.')
                db.execute('UPDATE stock SET sold=sold+? WHERE day=?', (quantity, day))
                state['daily']['bought'] += quantity
            state[balance] -= total
            state['seeds'][key] = state['seeds'].get(key, 0) + quantity
            state['purchases'].insert(0, dict(at=now, seed=key, quantity=quantity, amount=total, kind=kind))
            notice = f'Đã mua {quantity} hạt {crop["name"]}.'
        elif action == 'plant':
            plot = self.plot(state, fields.get('plot'))
            key = fields.get('seed')
            crop, kind = self.seed(key)
            require(plot['unlocked'] and plot['plant'] is None, 'Hãy chọn một ô đất trống đã mở.')
            require(state['seeds'].get(key, 0) > 0, 'Bạn chưa có hạt giống này trong kho.')
            state['seeds'][key] -= 1
            plot['plant'] = dict(crop=crop['id'], name=crop['name'], kind=kind, stage=0,
                                  stage_seconds=crop['hours'] * 1800, progress=0,
                                  needs_water=True, started=None, planted_at=now,
                                  reward=copy.deepcopy(crop['voucher'] if kind == 'voucher' else crop[f'{kind}_reward']))
            notice = f'Đã trồng {crop["name"]}. Tưới nước để cây bắt đầu lớn.'
        elif action == 'plant_many':
            key = fields.get('seed')
            self.seed(key)
            indices = fields.get('plots')
            require(isinstance(indices, list) and 1 <= len(indices) <= 16,
                    'Chọn từ 1 đến 16 ô đất để gieo hạt.')
            plots = [self.plot(state, index) for index in indices]
            available = state['seeds'].get(key, 0)
            require(available > 0, 'Bạn đã hết hạt giống này.')
            eligible = list(dict.fromkeys(p['id'] for p in plots if p['unlocked'] and p['plant'] is None))
            eligible = eligible[:available]
            require(eligible, 'Không có ô đất trống đã mở trong vùng chọn.')
            for index in eligible:
                self.perform(db, state, now, 'plant', {'plot': index, 'seed': key})
            notice = f'Đã gieo {len(eligible)} hạt. Tưới nước để cây bắt đầu phát triển.'
        elif action == 'water':
            plot = self.plot(state, fields.get('plot'))
            plant = plot['plant']
            require(plant and plant['stage'] < 2 and plant['needs_water'], 'Cây này chưa cần tưới nước.')
            plant['needs_water'] = False
            plant['started'] = self.logical_time(state, now)
            self.count(state, 'water')
            notice = f'Đã tưới {plant["name"]}.'
        elif action == 'water_many':
            indices = fields.get('plots')
            require(isinstance(indices, list) and 1 <= len(indices) <= 16,
                    'Chọn từ 1 đến 16 ô để tưới.')
            plots = [self.plot(state, index) for index in indices]
            thirsty = list(dict.fromkeys(p['id'] for p in plots if p['unlocked'] and p['plant']
                                         and p['plant']['stage'] < 2 and p['plant']['needs_water']))
            require(thirsty, 'Không có cây cần tưới trong vùng chọn.')
            for index in thirsty:
                self.perform(db, state, now, 'water', {'plot': index})
            notice = f'Đã tưới {len(thirsty)} cây.'
        elif action == 'harvest':
            plot = self.plot(state, fields.get('plot'))
            plant = plot['plant']
            require(plant and plant['stage'] == 2, 'Cây chưa trưởng thành để thu hoạch.')
            produce = dict(id=secrets.token_hex(8), crop=plant['crop'], name=plant['name'], kind=plant['kind'],
                           reward=plant['reward'], harvested_at=now, sold=False)
            state['produce'].insert(0, produce)
            if plant['kind'] == 'coin':
                state['coins'] += plant['reward']
                notice = f'Thu hoạch {plant["name"]}: +{plant["reward"]:,} xu.'
            elif plant['kind'] == 'voucher':
                state['vouchers'].insert(0, dict(plant['reward'], id=secrets.token_hex(6).upper(),
                                                crop=plant['crop'], issued_at=now, expires_at=now + 30 * 86400))
                notice = f'Đã nhận voucher {plant["reward"]["label"]} vào tài khoản.'
            else:
                notice = f'Đã thu hoạch {plant["name"]}. Vào kho để bán cho Shop.'
            plot['plant'] = None
            self.count(state, 'harvest')
        elif action == 'harvest_all':
            ready = [p['id'] for p in state['plots'] if p['plant'] and p['plant']['stage'] == 2]
            require(ready, 'Chưa có cây trưởng thành để thu hoạch.')
            for index in ready:
                self.perform(db, state, now, 'harvest', {'plot': index})
            notice = f'Đã thu hoạch {len(ready)} cây. Xu/voucher đã nhận; nông sản hạt tiền được đưa vào kho.'
        elif action == 'sell':
            produce = next((p for p in state['produce'] if p['id'] == fields.get('produce')), None)
            require(produce and produce['kind'] == 'money' and not produce['sold'], 'Nông sản không còn bán được.')
            state['wallet'] += produce['reward']
            produce['sold'] = True
            produce['sold_at'] = now
            notice = f'Đã bán {produce["name"]}: +{produce["reward"]:,} đ vào ví mô phỏng.'
        elif action == 'unlock':
            plot = self.plot(state, fields.get('plot'))
            require(not plot['unlocked'], 'Ô đất đã được mở.')
            price = 500 + (sum(p['unlocked'] for p in state['plots']) - 7) * 250
            require(state['coins'] >= price, 'Không đủ xu mở đất.')
            state['coins'] -= price
            plot['unlocked'] = True
            notice = f'Đã mở ô đất {plot["id"] + 1} với {price:,} xu.'
        elif action == 'claim':
            task = next((t for t in TASKS if t['id'] == fields.get('task')), None)
            require(task, 'Nhiệm vụ không hợp lệ.')
            require(state['daily']['counts'].get(task['id'], 0) >= task['target'], 'Bạn chưa hoàn thành nhiệm vụ.')
            require(task['id'] not in state['daily']['claimed'], 'Phần thưởng đã được nhận.')
            state['daily']['claimed'].append(task['id'])
            if 'coins' in task:
                state['coins'] += task['coins']
            else:
                state['seeds'][task['seed']] = state['seeds'].get(task['seed'], 0) + 1
            notice = f'Đã nhận thưởng: {task["reward"]}.'
        elif action == 'demo_order':
            require(state['daily']['counts'].get('order', 0) == 0, 'Đã tạo đơn hàng mô phỏng hôm nay.')
            require(state['wallet'] >= 20000, 'Cần 20.000 đ trong ví mô phỏng để tạo đơn hàng.')
            state['wallet'] -= 20000
            state['orders'].insert(0, dict(id=secrets.token_hex(5), amount=20000, at=now, demo=True))
            self.count(state, 'order')
            notice = 'Đơn hàng mô phỏng 20.000 đ hoàn thành. Nhận hạt voucher ở bảng nhiệm vụ.'
        elif action == 'ad_start':
            require(state['daily']['counts'].get('ad', 0) == 0, 'Đã xem quảng cáo hôm nay.')
            state['daily']['ad_started'] = now
            return 'Quảng cáo mô phỏng bắt đầu. Chờ đủ 5 giây để hoàn thành.'
        elif action == 'ad_complete':
            started = state['daily']['ad_started']
            require(started is not None and now - started >= 5, 'Hãy xem đủ 5 giây.')
            require(state['daily']['counts'].get('ad', 0) == 0, 'Đã hoàn thành quảng cáo hôm nay.')
            self.count(state, 'ad')
            state['daily']['ad_started'] = None
            notice = 'Đã xem quảng cáo mô phỏng. Nhận 100 xu ở bảng nhiệm vụ.'
        elif action == 'demo_add':
            currency = fields.get('currency')
            amount = fields.get('amount')
            require(currency in ['wallet', 'coins'], 'Chỉ cộng được tiền ví mô phỏng hoặc xu.')
            require(type(amount) is int and 1 <= amount <= 1000000000,
                    'Nhập số nguyên từ 1 đến 1.000.000.000.')
            state[currency] += amount
            unit = 'đ vào ví mô phỏng' if currency == 'wallet' else 'xu'
            notice = f'[Test] Đã thêm {amount:,} {unit}.'
        elif action == 'demo_grow':
            plots = [self.plot(state, fields['plot'])] if 'plot' in fields else state['plots']
            plants = [p['plant'] for p in plots if p['plant'] and p['plant']['stage'] < 2]
            require(plants, 'Không có cây đang phát triển trong các ô đã chọn.')
            for plant in plants:
                plant.update(stage=2, progress=1, needs_water=False, started=None)
            notice = f'[Test] {len(plants)} cây đã trưởng thành. Bạn có thể thu hoạch.'
        elif action == 'speed':
            speed = fields.get('speed')
            require(type(speed) is int and speed in [1, 3600], 'Tốc độ không hợp lệ.')
            state['clock'] = dict(anchor=now, value=self.logical_time(state, now), speed=speed)
            return 'Đã bật tăng tốc: 1 giây = 1 giờ.' if speed == 3600 else 'Đã trở về thời gian thực.'
        else:
            raise GameError('Thao tác không hợp lệ.')
        self.log(state, now, notice)
        return notice
