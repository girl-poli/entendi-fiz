"""Vi&Entendi V50.9.6 — testes de interface locais, sem chamadas à IA."""
from pathlib import Path
import json
import re
import sys
from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:8000'
OUT = Path('tests/evidencias_frontend')
OUT.mkdir(parents=True, exist_ok=True)
results = []

def contains(locator, text):
    expect(locator).to_contain_text(text, timeout=10000)

def open_investor(p, inv='INV-01'):
    p.goto(f'{BASE}/?investidor={inv}&mes=2026-11')
    expect(p.locator('.hero').first).to_be_visible()
    expect(p.locator('#month option')).to_have_count(12)
    expect(p.locator('#investor')).to_have_value(inv)

def open_prof(p, mode, advisor='a1'):
    p.goto(f'{BASE}/gestao?assessor={advisor}&mes=2026-11#{mode}')
    expect(p.locator('#conteudo')).to_be_visible()
    expect(p.locator('#mes option')).to_have_count(12)
    expect(p.locator('#mes')).to_have_value('2026-11')

def investors(p):
    for i, name in enumerate(['Ana','Bruno','Carla','Daniel','Eduardo'], 1):
        inv = f'INV-0{i}'
        if i == 1: open_investor(p)
        else:
            p.locator('#investor').select_option(inv)
            expect(p.locator('.intro h2')).to_have_text(f'Olá, {name}!')
            expect(p.locator('#month option')).to_have_count(12)
        contains(p.locator('.intro h2'), name)
        contains(p.locator('#audit-status'), 'fechou')
        if i == 1: contains(p.locator('.hero').first, '40.299,83')

def investor_months(p):
    open_investor(p)
    for m in ['2026-01','2026-11','2026-10']:
        p.locator('#month').select_option(m)
        contains(p.locator('#audit-status'), 'fechou')
        expect(p.locator('#audit-history tr')).to_have_count(12)
    p.locator('#audit-details > summary').click()
    expect(p.locator('#audit-details')).to_have_attribute('open','')
    assert p.locator('#audit-rows tr').count() > 0
    if not p.locator('#source-records').evaluate('(el)=>el.open'):
        p.locator('#source-records > summary').click()
    assert p.locator('#source-rows tr').count() > 0

def advisor_scopes(p):
    for a, ids in [('a1',['INV-01','INV-02']),('a2',['INV-04','INV-05']),('a3',['INV-03'])]:
        open_prof(p,'assessor',a)
        expect(p.locator('#clientes [data-history]')).to_have_count(len(ids))
        assert sorted(p.locator('#clientes [data-history]').evaluate_all('(els)=>els.map(e=>e.dataset.history)')) == ids

def advisor_detail(p):
    open_prof(p,'assessor')
    p.locator('[data-history="INV-01"]').click()
    expect(p.locator('#clientHistory')).to_be_visible()
    contains(p.locator('#clientHistory'), 'Ana')
    contains(p.locator('#clientHistory'), '40.299,83')
    p.locator('#clientHistory .history-close').click()
    expect(p.locator('#clientHistory')).to_be_hidden()

def advisor_filters_plan(p):
    open_prof(p,'assessor')
    p.locator('#advisorGoals .goal-link').nth(2).click()
    expect(p.locator('#clientes [data-history]')).to_have_count(0)
    p.locator('#farolFilters [data-farol="todos"]').click()
    p.locator('[data-client="INV-02"]').check()
    p.locator('[data-plan="INV-02"]').fill('500')
    contains(p.locator('#planProjection'),'900,00')
    contains(p.locator('#planProjection'),'Você atingiria sua meta mensal')

def funds(p):
    open_prof(p,'gestor')
    contains(p.locator('#cards'),'227.524,01')
    expect(p.locator('[data-fund91]')).to_have_count(2)
    p.locator('[data-fund91="AT-01"]').click()
    expect(p.locator('#fundDetail')).to_be_visible()
    contains(p.locator('#fundDetail'),'131.515,01')
    p.locator('#fundExtra92').fill('800')
    contains(p.locator('#fundProjection92'),'3.800,00')
    contains(p.locator('#fundProjection92'),'132.315,01')
    p.locator('#fundClose91').click()
    expect(p.locator('#fundDetail')).to_be_hidden()
    p.locator('[data-fund91="AT-02"]').click()
    contains(p.locator('#fundDetail'),'96.009,01')

def team_feedback(p):
    open_prof(p,'equipe')
    contains(p.locator('#cards'),'227.524,01')
    expect(p.locator('[data-team95]')).to_have_count(3)
    assert p.locator('[data-team95]').evaluate_all('(els)=>els.map(e=>e.dataset.team95)') == ['a1','a2','a3']
    drafts=[]
    for a,n in [('a1','01'),('a2','02'),('a3','03')]:
        p.locator(f'[data-team95="{a}"]').click()
        expect(p.locator('#teamDetail95')).to_be_visible()
        contains(p.locator('#teamDetail95'),f'Assessor {n}')
        contains(p.locator('#teamDetail95'),'Pontos de reconhecimento')
        contains(p.locator('#teamDetail95'),'Pontos de desenvolvimento')
        contains(p.locator('#teamDetail95'),'Composição da carteira')
        drafts.append(p.locator('#feedbackText96').inner_text())
        p.locator('#closeTeam95').click()
        expect(p.locator('#teamDetail95')).to_be_hidden()
    assert len(set(drafts)) == 3 and all(len(d)>30 for d in drafts)

def team_goals(p):
    open_prof(p,'equipe')
    p.locator('#editTeam95').click()
    p.locator('#team95-a1-flow').fill('2')
    p.locator('#team95-a1-participation').fill('60')
    p.locator('#team95-a1-newGoal').fill('6')
    p.locator('#saveTeam95').click()
    contains(p.locator('#teamSettings95'),'1.785,41')
    data=p.evaluate("JSON.parse(localStorage.getItem('vientendi.demo.metas.v2'))")
    entry=data['2026-11|a1']
    assert (entry['flow'],entry['participation'],entry['newGoal']) == (2,60,6)
    open_prof(p,'assessor','a1')
    contains(p.locator('#advisorGoals'),'1.785,41')
    p.locator('#mes').select_option('2026-10')
    expect(p.locator('#advisorGoals')).not_to_contain_text('1.785,41')

def clipboard(p):
    open_prof(p,'equipe')
    p.context.grant_permissions(['clipboard-read','clipboard-write'], origin=BASE)
    p.locator('[data-team95="a1"]').click()
    expected=p.locator('#feedbackText96').text_content()
    p.locator('#copyFeedback96').click()
    contains(p.locator('#feedbackStatus96'),'Feedback copiado')
    assert p.evaluate('navigator.clipboard.readText()') == expected

def mobile(p):
    p.set_viewport_size({'width':390,'height':844})
    for mode in ['investidor','assessor','gestor','equipe']:
        if mode=='investidor': open_investor(p)
        else: open_prof(p,mode)
        widths=p.evaluate('({doc:document.documentElement.scrollWidth,view:innerWidth})')
        assert widths['doc'] <= widths['view']+2, f'{mode}: largura {widths}'
        p.screenshot(path=str(OUT/f'mobile_{mode}.png'),full_page=True)

cases=[('Investidor: cinco perfis e saldo',investors),('Investidor: meses e origem',investor_months),('Assessor: escopo dos tres perfis',advisor_scopes),('Assessor: detalhe do cliente',advisor_detail),('Assessor: filtro e planejamento',advisor_filters_plan),('Gestor: fundos e simulacao',funds),('Gerente: ranking e feedback',team_feedback),('Gerente: metas compartilhadas e periodo',team_goals),('Gerente: copiar feedback',clipboard),('Responsividade: largura de 390px',mobile)]

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    for i,(name,fn) in enumerate(cases,1):
        ctx=browser.new_context(viewport={'width':1440,'height':1000})
        # Impede chamadas externas e qualquer POST à API (inclusive IA).
        ctx.route('**/*',lambda route: route.continue_() if route.request.url.startswith(BASE+'/') and route.request.method in ('GET','HEAD') else route.abort())
        p=ctx.new_page(); p.set_default_timeout(10000)
        errors=[]; p.on('pageerror',lambda e: errors.append(str(e)))
        try:
            fn(p)
            assert not errors, 'JavaScript: '+str(errors)
            print(f'OK    | {name}',flush=True)
            results.append({'teste':name,'status':'OK'})
        except Exception as e:
            print(f'FALHA | {name}: {e}',flush=True)
            results.append({'teste':name,'status':'FALHA','erro':str(e),'javascript':errors})
            try: p.screenshot(path=str(OUT/f'falha_{i:02}.png'),full_page=True,timeout=5000)
            except Exception: pass
        finally: ctx.close()
    browser.close()
(OUT/'resultado.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
ok=sum(r['status']=='OK' for r in results)
print(f'\nRESULTADO FRONTEND: {ok} aprovados | {len(results)-ok} falhas')
print('Evidencias: tests/evidencias_frontend/ | Sem chamadas a OpenAI.')
sys.exit(0 if ok==len(results) else 1)
