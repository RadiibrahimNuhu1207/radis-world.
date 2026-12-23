"""Offline discovery smoke test. Run from the project root with Django and Playwright Chromium installed."""
import datetime
import os
from pathlib import Path

import django
from django.conf import settings
from django.template.loader import render_to_string
from playwright.sync_api import sync_playwright

settings.configure(
    SECRET_KEY="offline-fixture",
    STATIC_URL="/static/",
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": ["world/templates"]}],
)
django.setup()
today=datetime.date.today()
data=dict(topics=[],regions=[],videos=[],art=[dict(id='untagged',title='Older art',kind='poem',lang='en',text='Legacy'),dict(id='sample',title='Test art',collection='poetry',kind='poem',lang='en',text='Example')],comics=[],audiobooks=[],history=[dict(id=str(i),m=today.month,d=today.strftime('%d-%m'),region=r,y=1990,cat='test',tr={'en':dict(title='Story '+r,text='A story',place='Test')}) for i,r in enumerate(['africa','tanzania','world'])],books=[dict(id=str(i),title='Book '+str(i),lang='en',author='Author',desc='One story',genre='Fiction',page_count=42,isbn='123456',chapters=[]) for i in range(10)],links=dict(writers='/writers/',orders='/print/',payments='/paypal/history/'))
html=render_to_string('world/index.html',{'data':data})
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
 for w in (375,1366):
    page=b.new_page(viewport=dict(width=w,height=800))
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    def serve(route):
        url=route.request.url
        if 'i18n.js' in url:route.fulfill(content_type='text/javascript',body=Path('world/static/world/i18n.js').read_text())
        elif route.request.resource_type=='document':route.fulfill(content_type='text/html',body=html)
        else:route.abort()
    page.route('**/*',serve)
    page.add_init_script("""localStorage.setItem('rw:lang','"en"'); localStorage.setItem('rw:bk:b:2','0.3')""")
    page.goto('https://local.test/')
    print('Testing width',w)
    assert not errors
    cards=page.locator('#v-home [data-open]').evaluate_all('(els)=>els.map(e=>e.dataset.open)')
    assert len(cards)==len(set(cards)) and cards.count('b:2')==1,cards
    for route,selector in [('art','#v-art .card'),('library','#v-library a[href="/writers/"]'),('mylist','#v-mylist a[href="/print/"]'),('history','#rw-random'),('list/search:123456','#v-list .card'),('b-2','#sheet-in .rw-tools')]:
        page.goto('https://local.test/#'+route)
        page.wait_for_selector(selector,timeout=2200)
        if route=='art':assert page.locator('#v-art h2').all_inner_texts()==['Visual Poetry','More artwork']
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),route
    assert '42 pages' in page.locator('#sheet-in').inner_text()
    assert not errors,errors
    page.go_back()
    page.wait_for_selector('#v-list.on .card',timeout=2500)
    assert not page.locator('#sheet.on').count()
    page.close()
 b.close()
