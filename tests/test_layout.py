import os,shutil,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Layout(unittest.TestCase):
 def test_resize_and_focus(self):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN') or shutil.which('chromium'),args=['--no-sandbox'])
        tab=b.new_page(locale='tr-TR')
        tab.set_default_timeout(4000)
        state=dict(jobs=[],settings=dict(folder='D:/Files',language='tr'),tools={},core={},systemLanguage='tr',version='test')
        def serve(r):
            f=r.request.url.split('/')[-1]
            if f in ('index.html','app.js','style.css','lang.js','logo.png'):return r.fulfill(path=str(ROOT/'NovaDM'/f))
            r.fulfill(json=state if f=='state' else {'ok':True})
        tab.route('https://nova.test/**',serve)
        tab.goto('https://nova.test/index.html')
        tab.wait_for_function("document.querySelector('#version').textContent.includes('test')")
        for w,h in [(926,730),(1366,768),(1920,1080),(2560,1440),(1024,820)]:
            tab.set_viewport_size(dict(width=w,height=h))
            panel=tab.locator('.list-panel').bounding_box()
            foot=tab.locator('footer').bounding_box()
            with self.subTest(w=w,h=h):
                self.assertLessEqual(w-panel['x']-panel['width'],35)
                self.assertLessEqual(h-panel['y']-panel['height'],75)
                self.assertLessEqual(foot['y']+foot['height'],h)
        with self.subTest(check='headings'):
            self.assertTrue(tab.locator('.table-head span').evaluate_all('nodes=>nodes.every(n=>parseFloat(getComputedStyle(n).fontSize)>=12)'))
        for selector in ['header','.empty','header']:
            tab.locator(selector+' [data-dialog=file]').click()
            with self.subTest(entry=selector):
                self.assertEqual(tab.evaluate('document.activeElement.id'),'url')
                tab.keyboard.type('https://example.org/file')
                self.assertEqual(tab.input_value('#url'),'https://example.org/file')
            tab.locator('#cancel').click()
        state['jobs']=[dict(id=str(i),name=f'sample{i}.bin',url='https://example.org',kind='file',status='Kuyrukta',progress=0) for i in range(45)]
        tab.evaluate('refresh()')
        tab.wait_for_selector('.job')
        with self.subTest(check='scroll'):
            self.assertTrue(tab.locator('.list-panel').evaluate('n=>{n.scrollTop=500;return n.scrollTop>0 && n.querySelector(".table-head").getBoundingClientRect().top>=n.getBoundingClientRect().top}'))
        b.close()
if __name__=='__main__':unittest.main()
