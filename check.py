# Autotest : réponses iRail simulées (vrais horaires du 23/12/2026) ; heure figée à 11h55.
from playwright.sync_api import sync_playwright
import json, pathlib
ID={'Mouscron':'BE.NMBS.008885704','Courtrai':'BE.NMBS.008896008','Bruges':'BE.NMBS.008891009'}
def p(st,tm,pl,dr,delay=0,cx='0'): return dict(stationinfo={'id':ID[st]},vehicle='IC'+dr,stops={'stop':[dict(station='Roulers',scheduledArrivalTime='1798028160',arrivalDelay='0',arrivalCanceled='0')] if dr=='Ostende' else []},station=st,time=str(tm),platform=pl,delay=str(delay),canceled=cx,walking='0',direction={'name':dr})
def conn(d,delay=0,cx='0'):
    return dict(departure=p('Mouscron',1798025760+d,'1','Anvers-Central',0,cx),arrival=p('Bruges',1798029840+d,'8','Ostende'),
      vias={'via':[dict(arrival=p('Courtrai',1798026300+d,'3','x',delay),departure=p('Courtrai',1798026900+d,'2','Ostende'))]})
urls=[]; mode={'m':'ok'}
def handle(r):
    u=r.request.url; urls.append(u); H={'Access-Control-Allow-Origin':'*'}
    if 'stations' in u: return r.fulfill(json={'station':[{'id':'BE.NMBS.008896800','name':'Roulers','standardname':'Roeselare'}]},headers=H)
    if mode['m']=='err': return r.abort()
    n=urls and sum('connections' in x for x in urls)
    if mode['m']=='late': return r.fulfill(json={'connection':[conn(3600)] if 'from=BE.NMBS.008896008' in u else [conn(0,900)]},headers=H)
    if mode['m']=='trip': return r.fulfill(json={'connection':[conn(0)]},headers=H)
    r.fulfill(json={'connection':[conn(0),conn(3600,900),conn(7200,0,'1')] if 'time=1155' in u else [conn(7200),conn(10800)]},headers=H)
with sync_playwright() as w:
    b=w.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':844}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.clock.set_fixed_time(1798023300)
    pg.route('https://api.irail.be/**',handle); U='https://app.test/'; pg.route(U+'**',lambda r:r.fulfill(body=pathlib.Path('index.html').read_text(),content_type='text/html; charset=utf-8')); pg.goto(U)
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
    # Suivi : choisir un train puis avancer l'heure
    mode['m']='trip'; pg.goto(U+'#BE.NMBS.008891009%7CBruges'); pg.wait_for_selector('#list details'); pg.click('#lang')
    pg.click('text=Je prends ce train'); pg.wait_for_selector('#now .big')
    def at(ts): pg.clock.set_fixed_time(ts); pg.goto(f'{U}?{ts}{len(urls)}'); pg.wait_for_selector('#ltitle'); pg.wait_for_timeout(150); return pg.inner_text('#live')
    x=at(1798025000); assert 'Ton train part à 12:36, dans 13 min' in x, x
    x=at(1798025800); assert 'Tu descends à Courtrai (Kortrijk)' in x and 'prochain arrêt' in x, x
    pg.click('#other'); assert 'Mon trajet : Mouscron → Bruges' in pg.inner_text('#home')
    x=at(1798026400); assert 'Change de train maintenant Voie 2' in x and 'dans 9 min' in x, x
    x=at(1798027000); assert 'Tu descends à Bruges' in x and 'Encore 1 arrêt avant' in x and 'Prochain arrêt : Roulers' in x, x
    x=at(1798029700); assert 'Prépare-toi à descendre à Bruges' in x, x
    x=at(1798029900); assert 'Tu es arrivée à Bruges' in x, x
    mode['m']='late'; x=at(1798026400); pg.wait_for_selector('#alts button'); x=pg.inner_text('#live'); assert 'Changement impossible' in x and '13:36' in x, x
    mode['m']='err'; x=at(1798027000); assert 'Pas de connexion' in x, x
    pg.click('#stop'); pg.wait_for_timeout(200); assert 'Bonjour Tamara' in pg.inner_text('main') and pg.locator('#resume').is_hidden()
    # Déjà dans le train : train parti à 12:36, il est 12:50
    mode['m']='trip'; pg.clock.set_fixed_time(1798026600); pg.click('text=Bruges'); pg.click('text=Je suis déjà dans le train'); pg.wait_for_selector('text=Je suis dans ce train'); assert '12:36' in pg.inner_text('#list') and pg.inner_text('#lang')=='Русский'
    pg.click('text=Je suis dans ce train'); pg.wait_for_selector('#now .big'); assert 'Change de train maintenant' in pg.inner_text('#now')
    pg.click('#lang'); assert 'Сделай пересадку' in pg.inner_text('#now')
    assert pg.evaluate('document.documentElement.scrollWidth')<=390 and not errs, errs
    print('OK')
