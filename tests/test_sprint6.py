"""Sprint 6 acceptance checks against a disposable copy and a real browser."""
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

from playwright.sync_api import sync_playwright


class Sprint6Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='nexora-sprint6-')
        cls.runtime = Path(cls.temp.name) / 'source'
        shutil.copytree(Path(__file__).resolve().parents[1], cls.runtime,
                        ignore=shutil.ignore_patterns('__pycache__', '.git', 'artifacts', '*.zip'))
        with sqlite3.connect(cls.runtime / 'database/nvidia_store.db') as conn:
            conn.execute("UPDATE ai_settings SET key_main='', key_backup1='', key_backup2=''")
        conn.close()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        cls.base = f'http://127.0.0.1:{port}'
        cls.log = (Path(cls.temp.name) / 'server.log').open('w', encoding='utf-8')
        env = dict(os.environ, PYTHONUTF8='1', GROQ_API_KEY='')
        cls.server = subprocess.Popen(
            [sys.executable, '-c', f"from app import app; app.run(host='127.0.0.1',port={port},debug=False,use_reloader=False)"],
            cwd=cls.runtime, env=env, stdout=cls.log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        try:
            deadline = time.monotonic() + 40
            while True:
                try:
                    urllib.request.urlopen(cls.base, timeout=1).close()
                    break
                except OSError:
                    if cls.server.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError('Test server did not start; see ' + str(cls.log.name))
                    time.sleep(0.1)
            cls.playwright = sync_playwright().start()
            try:
                cls.browser = cls.playwright.chromium.launch(headless=True)
            except Exception:
                cls.browser = cls.playwright.chromium.launch(headless=True, channel='chrome')
        except Exception:
            cls.server.terminate()
            cls.server.wait(timeout=10)
            cls.log.close()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.terminate()
        cls.server.wait(timeout=10)
        cls.log.close()
        cls.temp.cleanup()

    def setUp(self):
        self.context = self.browser.new_context(viewport={'width':1440, 'height':1000})
        self.context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(self.base) else route.abort())
        self.page = self.context.new_page()
        self.page.set_default_timeout(10000)

    def tearDown(self):
        self.context.close()

    def open(self, path='/services/home/index.html'):
        self.page.goto(self.base + path, wait_until='networkidle', timeout=45000)
        self.page.wait_for_selector('#mainHeader')
        self.page.wait_for_function('!!window.__nividaCatInstance')

    def command(self, message):
        self.page.locator('#nividaCatCmdInput').fill(message)
        with self.page.expect_response('**/api/settings/cat-assistant/command', timeout=30000) as response:
            self.page.locator('#nividaCatCmdInput').press('Enter')
        payload = response.value.json()
        self.page.wait_for_function("document.querySelector('#globalSearchInput').value.length>0", timeout=30000)
        self.page.wait_for_function('!window.__nividaCatInstance.choreographyBusy', timeout=30000)
        return payload

    def api_command(self, message):
        response = self.context.request.post(self.base + '/api/settings/cat-assistant/command', data={'message':message})
        self.assertEqual(response.status, 200)
        return response.json()

    def test_header_stays_fixed_with_one_spacer_across_themes(self):
        self.open()
        for skin in ['executive_light','swiss_finance','apple_cupertino','muji_warm_paper',
                     'nordic_snow','oxford_academic','bloomberg_terminal','obsidian_luxury',
                     'emerald_tech','ocean_breeze','kyoto_autumn','tet_festival']:
            with self.subTest(skin=skin):
                self.page.evaluate('s=>applyNvidiaVisualSkin(s,false)', skin)
                self.page.evaluate('window.scrollTo(0,900)')
                state = self.page.evaluate('''()=>({top:mainHeader.getBoundingClientRect().top,
                  z:getComputedStyle(mainHeader).zIndex,position:getComputedStyle(mainHeader).position,
                  roots:[document.documentElement,document.body].map(e=>[getComputedStyle(e).filter,getComputedStyle(e).transform]),
                  extraSpacer:document.querySelector('#nxHeaderFixedSpacer')?.offsetHeight||0,
                  spacer:document.querySelector('#nvxHeaderStickySpacer').offsetHeight,height:mainHeader.offsetHeight})''')
                self.assertEqual(state['position'], 'fixed')
                self.assertEqual(state['top'], 0)
                self.assertEqual(state['z'], '2147483000')
                self.assertEqual(state['roots'], [['none','none'],['none','none']])
                self.assertEqual(state['extraSpacer'], 0, 'Header must reserve its height only once')
                self.assertAlmostEqual(state['spacer'], state['height'], delta=1)

    def test_search_microphone_and_suggestions_have_space(self):
        self.open()
        for width in [1440,1024,390]:
            with self.subTest(width=width):
                self.page.set_viewport_size({'width':width,'height':1000})
                self.page.wait_for_timeout(150)
                sizes = self.page.evaluate('''()=>{const a=globalSearchInput.getBoundingClientRect(),b=headerVoiceSearchBtn.getBoundingClientRect(),
                  s=nvSmartQuickSuggestRow.getBoundingClientRect();return {gap:b.left-a.right,vertical:s.top-a.bottom,
                  input:a.width,overflow:document.documentElement.scrollWidth>innerWidth}}''')
                self.assertGreaterEqual(sizes['gap'], 6)
                self.assertGreaterEqual(sizes['vertical'], 6)
                self.assertGreater(sizes['input'], 140)
                self.assertFalse(sizes['overflow'])

    def test_dropdowns_receive_pointer_over_product_filter(self):
        self.open()
        self.page.evaluate("window.scrollTo(0,scrollY+document.querySelector('#allProductsSection').getBoundingClientRect().top-100)")
        for text in ['Tiện Ích','Sàn Giao Dịch']:
            with self.subTest(menu=text):
                self.page.mouse.move(900,450)
                button = self.page.locator('.nv-topbar-dropdown-btn').filter(has_text=text)
                rect = button.bounding_box()
                self.page.mouse.move(rect['x']+rect['width']/2,rect['y']+rect['height']/2)
                self.page.wait_for_timeout(200)
                self.assertTrue(button.evaluate('''b=>{const m=b.nextElementSibling,r=m.getBoundingClientRect(),
                  f=document.querySelector('#allProductsSection').getBoundingClientRect(),y=Math.max(f.top+5,r.top+5);
                  return y<r.bottom&&m.contains(document.elementFromPoint(r.left+r.width/2,y))}'''))

    def test_settings_six_shortcuts_and_five_detail_panels(self):
        self.open('/services/settings/settings.html')
        self.assertEqual(self.page.locator('.nv-settings-quick-card').count(),6)
        self.assertEqual(self.page.locator('.nv-settings-nav-item').count(),5)
        self.assertEqual(self.page.locator('[data-settings-panel]:visible').count(),1)
        for category in ['cat1_theme','cat2_typography_header','cat3_accessibility','cat4_security_otp','cat5_icons_audio']:
            self.page.locator('#settingsNavBtn_'+category).click()
            self.assertEqual(self.page.locator('[data-settings-panel]:visible').count(),1)
            self.assertTrue(self.page.locator(f'[data-settings-panel="{category}"]').is_visible())
        self.page.locator('#quickCard_cat4_pin').click()
        self.assertTrue(self.page.locator('#walletPinAnchorBox').is_visible())

    def test_settings_widgets_keep_shortcuts_at_top_of_page(self):
        self.open('/services/settings/settings.html')
        for widget in ['nvxSettingsEmailOtpRewardCard','nvxSettingsUserArbitrationCourtCard']:
            self.assertTrue(self.page.locator('#'+widget).evaluate("e=>e.closest('[data-settings-panel]')?.dataset.settingsPanel==='cat4_security_otp'"))
        self.assertLess(self.page.locator('#settingsQuickJumpCardsGrid').bounding_box()['y'],600)

    def test_font_controls_have_valid_preview_and_scale_header(self):
        self.open('/services/settings/settings.html')
        self.page.locator('#quickCard_cat2').click()
        fonts=[]
        for mode in ['small','normal','large','xlarge']:
            self.page.locator(f'[data-scale-key="{mode}"]').click()
            self.assertNotIn('undefined', self.page.locator('#settingsFontPreviewMetaLabel').inner_text())
            fonts.append(self.page.locator('#globalSearchInput').evaluate('e=>parseFloat(getComputedStyle(e).fontSize)'))
        self.assertEqual(fonts,sorted(set(fonts)))
        self.open('/services/compare/compare.html')
        self.assertEqual(self.page.evaluate('document.documentElement.dataset.fontScale'),'xlarge')

    def test_header_height_modes_update_spacer_and_survive_reload(self):
        self.open('/services/settings/settings.html')
        self.page.locator('#quickCard_cat2').click()
        heights=[]
        for mode in ['ultra_compact','compact','standard','comfortable_tall']:
            self.page.locator(f'[data-height-key="{mode}"]').click()
            self.page.evaluate('window.scrollTo(0,0)')
            self.page.wait_for_timeout(150)
            h=self.page.locator('#mainHeader').evaluate('e=>e.offsetHeight')
            heights.append(h)
            self.assertAlmostEqual(self.page.locator('#nvxHeaderStickySpacer').evaluate('e=>e.offsetHeight'),h,delta=1)
        self.assertEqual(heights,sorted(set(heights)))
        self.page.reload(wait_until='networkidle')
        self.assertEqual(self.page.evaluate('document.documentElement.dataset.headerHeight'),'comfortable_tall')

    def test_hover_reports_again_after_leaving_same_element(self):
        self.open('/services/settings/settings.html')
        self.page.locator('#quickCard_cat3').click()
        self.page.locator('#settingsHoverColorInspectorSwitch').check()
        self.page.evaluate('''()=>{window.__reports=[];const original=window.inspectElementColorAndAnnounce;
          window.inspectElementColorAndAnnounce=e=>{window.__reports.push(e.innerText);return original(e)}}''')
        target=self.page.locator('#settingsNavBtn_cat2_typography_header')
        target.hover()
        self.page.wait_for_timeout(1100)
        self.assertEqual(self.page.evaluate('window.__reports.length'),0)
        self.page.wait_for_timeout(1100)
        self.assertEqual(self.page.evaluate('window.__reports.length'),1)
        self.page.mouse.move(900,900)
        target.hover()
        self.page.wait_for_timeout(2200)
        self.assertEqual(self.page.evaluate('window.__reports.length'),2)
        self.page.locator('#settingsHoverColorInspectorSwitch').uncheck()
        self.page.locator('#settingsNavBtn_cat1_theme').hover()
        self.page.wait_for_timeout(2200)
        self.assertEqual(self.page.evaluate('window.__reports.length'),2)

    def test_cat_can_double_click_hide_and_summon_without_changing_cart(self):
        self.open()
        self.page.evaluate('window.__nividaCatInstance.goToRestingSpot()')
        self.page.wait_for_timeout(700)
        self.page.locator('#nividaCatHitbox').dblclick(force=True)
        self.page.wait_for_function("window.__nividaCatInstance.state==='TUCKED_BEHIND_CHAT'",timeout=7000)
        self.page.locator('#catTuckToggleBtn').click()
        self.page.wait_for_function("window.__nividaCatInstance.surfaceMode==='floor'")
        self.assertEqual(self.page.evaluate('getCart()'),[])

    def test_search_only_cat_command_preserves_cart(self):
        self.open()
        payload=self.command('tìm RTX 4070')
        self.assertEqual(payload['action_type'],'SEARCH_ONLY_AUTO_CLICK')
        self.assertEqual(self.page.evaluate('getCart()'),[])
        self.assertIn('4070',self.page.locator('#globalSearchInput').input_value())

    def test_cat_purchase_uses_explicit_quantity_not_model_digits(self):
        for message,quantity in [('mua 1 RTX 4070',1),('mua 3 RTX 4070',3),('mua RTX 4090',1)]:
            with self.subTest(message=message):
                payload=self.api_command(message)
                self.assertEqual(payload['action_type'],'HUNT_AND_ADD_TO_CART')
                self.assertEqual(len(payload['products']),1)
                self.assertEqual(payload['products'][0].get('quantity',1),quantity)

    def test_search_and_recommendation_intent_never_becomes_purchase(self):
        for message in ['tìm RTX 4070','tìm sản phẩm RTX 4070','gợi ý RTX 4070']:
            with self.subTest(message=message):
                self.assertEqual(self.api_command(message)['action_type'],'SEARCH_ONLY_AUTO_CLICK')

    def test_cat_purchase_finishes_carry_animation_and_adds_requested_count(self):
        self.open()
        self.page.evaluate('''()=>{window.__states=[];const c=window.__nividaCatInstance,original=c.setCatState.bind(c);
          c.setCatState=(...args)=>{window.__states.push(args[0]);return original(...args)}}''')
        self.command('mua 2 RTX 4070')
        cart=self.page.evaluate('getCart()')
        self.assertEqual(len(cart),1)
        self.assertEqual(cart[0]['quantity'],2)
        self.assertIn('climb_spider_scramble',self.page.evaluate('window.__states'))
        self.assertIn('carrying',self.page.evaluate('window.__states'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
