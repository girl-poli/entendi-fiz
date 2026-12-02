"""Homologação V50.7: somente leitura, sem chamadas à OpenAI.
Execute na raiz do projeto com o servidor local ligado.
"""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
import json
import sys
from urllib.request import urlopen, Request
from urllib.error import HTTPError

BASE = 'http://127.0.0.1:8000'
INV = [f'INV-0{i}' for i in range(1, 6)]
MESES = ['2025-12'] + [f'2026-{i:02}' for i in range(1, 12)]
CARTEIRAS = {'ASS-01': set(INV[:2]), 'ASS-02': set(INV[3:]), 'ASS-03': {INV[2]}}
D = lambda n: Decimal(str(n))
def cent(n): return int((D(n)*100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
def perto(a,b): return abs(D(a)-D(b)) < D('0.005')
def exigir(ok, msg):
    if not ok: raise AssertionError(msg)
def api(path, status=200, body=None):
    req = Request(BASE+path, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type':'application/json'} if body is not None else {})
    try:
        with urlopen(req, timeout=15) as r:
            code, raw = r.status, r.read()
    except HTTPError as e:
        code, raw = e.code, e.read()
    exigir(code == status, f'{path}: HTTP {code}, esperado {status}')
    return json.loads(raw) if status == 200 and path.startswith('/api/') else raw

passou = falhou = 0

def teste(nome, fn):
    global passou, falhou
    try:
        fn(); passou += 1; print('OK   |',nome)
    except Exception as e:
        falhou += 1; print('FALHA|',nome, ':',str(e))

extratos = {}; totais = {}; pos_ids=set(); mov_ids=set()

def investidor(inv):
    x=api('/api/dados-extrato-completo/'+inv)
    ps,ms,rs=x['positions'],x['moves'],x['expected']
    exigir(len(ps)==24 and len(rs)==12, 'Quantidade de posições ou meses incorreta')
    exigir(all(p['investor']==inv for p in ps) and all(m['investidor']==inv for m in ms) and all(r[0]==inv for r in rs),'Dados fora do perfil')
    ids={p['id'] for p in ps}; mids={m['id'] for m in ms}
    exigir(len(ids)==len(ps) and len(mids)==len(ms) and not ids&pos_ids and not mids&mov_ids,'IDs duplicados')
    exigir(all(m['id_posicao'] in ids for m in ms),'Movimentação órfã')
    exigir(Counter(p['month'] for p in ps)=={m:2 for m in MESES},'Posições mensais incompletas')
    exigir({r[1] for r in rs}==set(MESES),'Meses incompletos')
    for r in rs:
        mes=r[1]; soma=[D(0)]*9
        pp=[p for p in ps if p['month']==mes]
        exigir({p['asset'] for p in pp}=={'AT-01','AT-02'},f'{mes}: fundos incorretos')
        for p in pp:
            mm=[m for m in ms if m['id_posicao']==p['id']]
            exigir(all(m['mes']==mes and m['ativo']==p['asset'] and m['tipo'] in ('Aporte','Resgate','Taxa') for m in mm),'Movimentação incompatível')
            def s(t): return sum((D(m['valor_BRL']) for m in mm if m['tipo']==t),D(0))
            q,p0,p1,f0,f1=map(D,(p['qty'],p['p0'],p['p1'],p['fx0'],p['fx1']))
            dep,wd,fee=s('Aporte'),s('Resgate'),s('Taxa')
            ini=q*p0*f0; ativo=q*(p1-p0)*f0; fx=q*p1*(f1-f0); net=ativo+fx-fee; usd=q*p1+(dep-wd-fee)/f1; final=usd*f1
            exigir(perto(final,ini+dep-wd+net),f'{p["id"]}: posição não concilia')
            soma=[a+b for a,b in zip(soma,[ini,dep,wd,ativo,fx,fee,net,final,usd])]
        exigir(all(perto(a,b) for a,b in zip(soma,r[2:11])),f'{mes}: divergência do gabarito')
        exigir(perto(r[11],0),f'{mes}: diferença registrada')
        ini,dep,wd,final=map(cent,(r[2],r[3],r[4],r[9]))
        exigir(abs(final-ini-dep+wd-cent(r[8]))<=2,f'{mes}: resultado em centavos divergente')
    extratos[inv]=x; totais[inv]=cent(next(r[9] for r in rs if r[1]=='2026-11')); pos_ids.update(ids); mov_ids.update(mids)

def volume():
    exigir(len(extratos)==5 and len(pos_ids)==120 and len(mov_ids)==139,'Volume incompleto')
    exigir(sum(len(x['expected']) for x in extratos.values())==60,'Total de extratos incorreto')
    exigir(sum(totais.values())==22752401,'Patrimônio consolidado divergente')

def carteira(perfil,codigo,ids):
    x=api(f'/api/perfis/{perfil}/{codigo}')
    exigir({c['id'] for c in x['clientes']}==ids,'Clientes fora do escopo')
    exigir(Counter(r[0] for r in x['expected'])=={i:12 for i in ids},'Resumos fora do escopo')
    exigir(Counter(p['investor'] for p in x['fundRows'])=={i:24 for i in ids},'Posições fora do escopo')
    exigir(sum(cent(r[9]) for r in x['expected'] if r[1]=='2026-11')==sum(totais[i] for i in ids),'Saldo divergente')
    if perfil=='gerente': exigir({(v['assessor'],v['investidor']) for v in x['vinculos']}=={(a,i) for a,ii in CARTEIRAS.items() for i in ii},'Vínculos divergentes')

def gestor():
    x=api('/api/perfis/gestor/GES-01')
    exigir(set(x)=={'perfil','id','fundos','consolidado','demonstracao'},'Campos inesperados no gestor')
    exigir(len(x['fundos'])==24 and len(x['consolidado'])==12,'Histórico incompleto')
    exigir(all(set(p)=={'month','fund','initial','asset','fx','fee','final','deposit','withdraw'} for p in x['fundos']),'Campos individuais no gestor')
    for r in x['consolidado']:
        exigir(set(r)=={'month','initial','deposit','withdraw','asset','fx','fee','final','net','adjust'},'Campos inesperados no consolidado')
        exigir(r['initial']+r['deposit']-r['withdraw']+r['net']==r['final'],'Consolidação não fecha')
        exigir(r['asset']+r['fx']-r['fee']+r['adjust']==r['net'],'Componentes não fecham')
    exigir(next(r['final'] for r in x['consolidado'] if r['month']=='2026-11')==22752401,'Saldo do gestor divergente')

def limites():
    from backend.seguranca import Limites, validar_json
    clock=[0]; l=Limites(relogio=lambda:clock[0]);
    for _ in range(8):
        exigir(l.entrar('a'),'Bloqueio prematuro'); l.sair()
    exigir(not l.entrar('a'),'Limite IP falhou'); clock[0]=61
    exigir(l.entrar('a') and l.entrar('b') and not l.entrar('c'),'Limite simultâneo falhou'); l.sair(); l.sair()
    l=Limites(relogio=lambda:0)
    for i in range(30):
        exigir(l.entrar(str(i)),'Limite global prematuro'); l.sair()
    exigir(not l.entrar('novo'),'Limite global falhou')
    exigir(not validar_json({'pergunta':'x','historico':[{'role':'system','content':'x'}]},'/api/lina'),'Histórico system aceito')

if __name__=='__main__':
    teste('Servidor V50.6.4',lambda: exigir(api('/api/status')['versao']=='V50.6.4','Versão diferente'))
    for inv in INV: teste(inv+' — 12 extratos e 24 posições',lambda inv=inv:investidor(inv))
    teste('Volume total e patrimônio',volume)
    for a,ids in CARTEIRAS.items(): teste(a+' — escopo e saldo',lambda a=a,ids=ids:carteira('assessor',a,ids))
    teste('Gerente — escopo e vínculos',lambda:carteira('gerente','GER-01',set(INV)))
    teste('Gestor — agregação e conciliação',gestor)
    for path in ['/api/dados-extrato-completo','/api/dados-extrato','/api/dados-extrato-completo/INV-99','/api/perfis/assessor/ASS-99']:
        teste('HTTP 404 '+path,lambda path=path:api(path,404))
    for path in ['/','/gestao']: teste('Página '+path,lambda path=path:exigir(b'<html' in api(path).lower(),'HTML ausente'))
    teste('Histórico inválido bloqueado pela API',lambda:api('/api/lina',422,{'pergunta':'teste','historico':[{'role':'system','content':'teste'}]}))
    teste('Limites locais sem IA',limites)
    print(f'\nRESULTADO: {passou} aprovados | {falhou} falhas')
    print('Não foram feitas chamadas à OpenAI. Teste de limite local não comprova proteção distribuída.')
    sys.exit(bool(falhou))
