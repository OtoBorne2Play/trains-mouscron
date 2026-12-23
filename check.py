# Autotest : réponses iRail simulées (vrais horaires du 23/12/2026) ; heure figée à 11h55.
from playwright.sync_api import sync_playwright
import json, pathlib
def p(st,tm,pl,dr,delay=0,cx='0'): return dict(station=st,time=str(tm),platform=pl,delay=str(delay),canceled=cx,walking='0',direction={'name':dr})
def conn(d,delay=0,cx='0'):
    return dict(departure=p('Mouscron',1798025760+d,'1','Anvers-Central',0,cx),arrival=p('Bruges',1798029840+d,'8','Ostende'),
      vias={'via':[dict(arrival=p('Courtrai',1798026300+d,'3','x',delay),departure=p('Courtrai',1798026900+d,'2','Ostende'))]})
urls=[]; mode={'m':'ok'}
def handle(r):
    u=r.request.url; urls.append(u); H={'Access-Control-Allow-Origin':'*'}
    if 'stations' in u: return r.fulfill(json={'station':[{'id':'BE.NMBS.008896800','name':'Roulers','standardname':'Roeselare'}]},headers=H)
    if mode['m']=='err': return r.abort()
    n=urls and sum('connections' in x for x in urls)
    r.fulfill(json={'connection':[conn(0),conn(3600,900),conn(7200,0,'1')] if 'time=1155' in u else [conn(7200),conn(10800)]},headers=H)
with sync_playwright() as w:
    b=w.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':844}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.clock.set_fixed_time(1798023300)
    pg.route('https://api.irail.be/**',handle); pg.goto(pathlib.Path('index.html').resolve().as_uri())
    pass
    pg.click('text=Bruges'); pg.wait_for_selector('details'); txt=pg.inner_text('main')
    assert '12:36 → 13:44' in txt and '10 min' in txt and '1 changement, à Courtrai (Kortrijk)' in txt and 'Oostende' in txt, txt
    assert 'Changement impossible' in txt and 'Train supprimé' in txt
    assert 'date=231226&time=1155' in urls[-1], urls[-1]
    pass
    pg.click('#more'); pg.wait_for_function("document.querySelectorAll('details').length==4"); assert 'time=1437' in urls[-1], urls[-1]
    pg.click('text=Retour'); pg.wait_for_selector('details'); assert 'from=BE.NMBS.008891009&to=BE.NMBS.008885704' in urls[-1]
    pg.click('text=Dernier train'); pg.wait_for_timeout(200); assert 'date=241226&time=0300&timesel=arrival' in urls[-1], urls[-1]
    assert pg.locator('details').count()==1 and '15:36' in pg.inner_text('#list')
    pg.click('text=Demain matin'); pg.wait_for_timeout(100); assert 'date=241226&time=0700' in urls[-1], urls[-1]
    pg.click('#lang'); assert 'Брюгге (Brugge)' in pg.inner_text('h1#route'); pass
    mode['m']='err'; pg.click('text=Ближайший поезд'); pg.wait_for_selector('.bad'); assert 'Попробуй ещё раз' in pg.inner_text('main')
    pg.click('#back'); pg.fill('#q','roes'); assert 'Roulers (Roeselare)' in pg.inner_text('#found')
    pg.fill('#q','брю'); assert 'Брюгге' in pg.inner_text('#found')
    assert pg.evaluate('document.documentElement.scrollWidth')<=390 and not errs, errs
    print('OK')
