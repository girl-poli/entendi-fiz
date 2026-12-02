"""Completa as fontes fictícias de Daniel e Eduardo sem modificar a V50.1."""
import sqlite3, json, calendar, math
from pathlib import Path
from datetime import datetime
BANCO=Path(__file__).resolve().parent.parent/'database'/'vi_entendi.db'

def conferir(a,b):
    if not math.isclose(a,b,rel_tol=0,abs_tol=0.0001):
        raise ValueError(f'Divergência: {a} != {b}')

def gerar(c):
    c.row_factory=sqlite3.Row
    ps=[]; ms=[]; sums={}
    extra=list(c.execute('SELECT * FROM demo_posicoes_extra ORDER BY investidor,mes,fundo'))
    if len(extra)!=48: raise ValueError('Esperadas 48 posições adicionais da V50.1')
    for r in extra:
        inv,m,f=r['investidor'],r['mes'],r['fundo']
        q=c.execute('''SELECT "Cota inicial USD", "Cota final USD", "FX inicial BRL/USD", "FX final BRL/USD" FROM cotacoes WHERE Investidor='INV-01' AND "Mês"=? AND Ativo=?''',(m,f)).fetchall()
        if len(q)!=1: raise ValueError('Cotação de referência ausente ou duplicada')
        p0,p1,fx0,fx1=q[0]; qty=r['inicial']/(p0*fx0)
        pid=r['id']; quote='COT-'+pid
        p=dict(id=pid,investor=inv,month=m,asset=f,quote=quote,qty=qty,p0=p0,p1=p1,fx0=fx0,fx1=fx1)
        ps.append(p)
        a=qty*(p1-p0)*fx0; x=qty*p1*(fx1-fx0); d,w,t=r['aporte'],r['resgate'],r['taxa']; z=qty*p1*fx1+d-w-t
        for u,v in [(a,r['efeito_ativo']),(x,r['efeito_cambio']),(z,r['final'])]: conferir(u,v)
        y,mo=map(int,m.split('-')); day=f'{m}-{calendar.monthrange(y,mo)[1]:02d}'
        for typ,val in [('Aporte',d),('Resgate',w),('Taxa',t)]:
            if val:
                ms.append(dict(id=f'MOV-{pid}-{typ}',investidor=inv,perfil='Sintético complementar',data=day,mes=m,tipo=typ,ativo=f,quantidade=val/(p1*fx1),preco_unitario=p1,moeda='USD',cambio_aplicado=fx1,tarifa_BRL=val if typ=='Taxa' else 0,valor_BRL=val,id_posicao=pid))
        vals=[r['inicial'],d,w,a,x,t,a+x-t,z,z/fx1]
        g=sums.setdefault((inv,m),[0]*9)
        for i,v in enumerate(vals): g[i]+=v
    es=list(c.execute('SELECT * FROM demo_resumo_extra ORDER BY investidor,mes'))
    if len(es)!=24 or len(sums)!=24: raise ValueError('Esperados 24 resumos adicionais')
    for r in es:
        for a,b in zip(sums[(r['investidor'],r['mes'])], [r[k] for k in ('inicial','aporte','resgate','efeito_ativo','efeito_cambio','taxa','resultado','final','final_usd')]): conferir(a,b)
    return ps,ms

def migrar(banco=BANCO):
    banco=Path(banco)
    if not banco.is_file(): raise FileNotFoundError(banco)
    backup=banco.with_name('vi_entendi_antes_detalhes_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.db')
    with sqlite3.connect(banco) as c:
        with sqlite3.connect(backup) as b: c.backup(b)
        c.execute('BEGIN IMMEDIATE'); ps,ms=gerar(c)
        for table,rs in [('demo_extrato_posicoes',ps),('demo_extrato_movimentos',ms)]:
            c.execute(f'CREATE TABLE IF NOT EXISTS {table}(id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            c.executemany(f'INSERT OR IGNORE INTO {table} VALUES (?,?)',[(r['id'],json.dumps(r,ensure_ascii=False,sort_keys=True)) for r in rs])
            if {tuple(r) for r in c.execute(f'SELECT * FROM {table}')}!={(r['id'],json.dumps(r,ensure_ascii=False,sort_keys=True)) for r in rs}: raise ValueError('Dados existentes divergentes: '+table)
        print(f'OK: {len(ps)} posições detalhadas e {len(ms)} movimentações sintéticas adicionais')
        print('OK: 24 resumos adicionais conciliados; base anterior preservada')
        print('Backup:',backup)
if __name__=='__main__': migrar()
