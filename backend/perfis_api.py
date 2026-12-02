"""V50.2: consultas demonstrativas, somente leitura. Não constitui autenticação."""
from pathlib import Path
from contextlib import closing
import sqlite3
import math
from fastapi import APIRouter, HTTPException

BANCO = Path(__file__).resolve().parent.parent / 'database' / 'vi_entendi.db'
router = APIRouter(prefix='/api/perfis', tags=['Perfis demonstrativos'])

RESUMO = '''SELECT Investidor, "Mês", "Saldo inicial BRL", "Aportes BRL", "Resgates BRL", "Efeito ativo BRL", "Efeito câmbio BRL", "Taxas BRL", "Resultado líquido BRL", "Saldo final BRL", "Saldo final USD", "Diferença BRL" FROM resumo
UNION ALL SELECT investidor, mes, inicial, aporte, resgate, efeito_ativo, efeito_cambio, taxa, resultado, final, final_usd, diferenca FROM demo_resumo_extra'''
POSICOES = '''SELECT "ID posição" AS id, Investidor AS investor, "Mês" AS month, Ativo AS fund, "Saldo inicial BRL" AS initial, "Efeito ativo BRL" AS asset, "Efeito câmbio BRL" AS fx, "Taxas BRL" AS fee, "Saldo final BRL" AS final, "Aporte BRL" AS deposit, "Resgate BRL" AS withdraw FROM posicoes
UNION ALL SELECT id, investidor, mes, fundo, inicial, efeito_ativo, efeito_cambio, taxa, final, aporte, resgate FROM demo_posicoes_extra'''

def conectar(banco):
    c=sqlite3.connect(Path(banco).resolve().as_uri()+'?mode=ro', uri=True)
    c.row_factory=sqlite3.Row
    return c

@router.get('/catalogo')
def catalogo():
    try:
        with closing(conectar(BANCO)) as c:
            return {k:[dict(r) for r in c.execute('SELECT id,nome FROM '+t+' ORDER BY id')] for k,t in [('investidores','demo_investidores'),('assessores','demo_assessores'),('gestores','demo_gestores'),('gerentes','demo_gerentes')]}
    except sqlite3.Error:
        raise HTTPException(503,'Banco multiperfil indisponível')

def carregar(perfil, codigo, banco=BANCO):
    # O identificador é selecionável na demonstração. Não é identidade autenticada.
    config={'investidor':('demo_investidores','SELECT id FROM demo_investidores WHERE id=?'), 'assessor':('demo_assessores','SELECT investidor FROM demo_assessor_cliente WHERE assessor=?'), 'gerente':('demo_gerentes','SELECT ac.investidor FROM demo_assessor_cliente ac JOIN demo_gerente_assessor ga ON ga.assessor=ac.assessor WHERE ga.gerente=?'), 'gestor':('demo_gestores',None)}
    if perfil not in config: raise HTTPException(404,'Perfil inexistente')
    tabela, consulta=config[perfil]
    with closing(conectar(banco)) as c:
        c.execute('BEGIN')
        if not c.execute('SELECT 1 FROM '+tabela+' WHERE id=?',(codigo,)).fetchone(): raise HTTPException(404,'Identificador inexistente')
        pos=[dict(r) for r in c.execute(POSICOES)]
        if perfil=='gestor':
            fundos={r[0] for r in c.execute('SELECT fundo FROM demo_gestor_fundo WHERE gestor=?',(codigo,))}
            # Agregação por fundo, sem nomes nem identificadores de clientes.
            grupos={}
            for p in pos:
                if p['fund'] not in fundos: continue
                key=(p['month'],p['fund'])
                g=grupos.setdefault(key,{'month':key[0],'fund':key[1], **{k:0 for k in ('initial','asset','fx','fee','final','deposit','withdraw')}})
                for k in ('initial','asset','fx','fee','final','deposit','withdraw'): g[k]+=p[k]
            # Concilia por cliente internamente, como na tela anterior, mas
            # devolve somente os totais mensais em centavos, sem identificação.
            campos=('initial','deposit','withdraw','asset','fx','fee','final')
            def cent(v):
                return int(math.copysign(math.floor((abs(v)+1e-10)*100+0.5),v))
            parciais={}
            for p in pos:
                if p['fund'] not in fundos: continue
                g=parciais.setdefault((p['investor'],p['month']),{k:0.0 for k in campos})
                for k in campos: g[k]+=p[k]
            # Quando todos os fundos estão no escopo, usa os mesmos resumos
            # reconciliados da versão anterior para preservar os centavos.
            if {p['fund'] for p in pos} <= fundos:
                parciais={(r[0],r[1]):dict(zip(campos,(r[2],r[3],r[4],r[5],r[6],r[7],r[9]))) for r in c.execute(RESUMO)}
            consolidados={}
            for (_,mes),val in parciais.items():
                r=consolidados.setdefault(mes,{'month':mes, **{k:0 for k in campos},'net':0,'adjust':0})
                v={k:cent(val[k]) for k in campos}
                n=v['final']-v['initial']-v['deposit']+v['withdraw']
                for k in campos: r[k]+=v[k]
                r['net']+=n
                r['adjust']+=n-v['asset']-v['fx']+v['fee']
            return {'perfil':perfil,'id':codigo,'fundos':sorted(grupos.values(),key=lambda x:(x['month'],x['fund'])),'consolidado':sorted(consolidados.values(),key=lambda x:x['month']),'demonstracao':True}
        ids={r[0] for r in c.execute(consulta,(codigo,))}
        clientes=[dict(r) for r in c.execute('SELECT id,nome FROM demo_investidores ORDER BY id') if r['id'] in ids]
        resumo=[list(r) for r in c.execute(RESUMO) if r[0] in ids]
        pos=[p for p in pos if p['investor'] in ids]
        links=[dict(r) for r in c.execute('SELECT ac.investidor, ac.assessor FROM demo_assessor_cliente ac JOIN demo_gerente_assessor ga ON ga.assessor=ac.assessor WHERE ga.gerente=?',(codigo,)) if r['investidor'] in ids] if perfil=='gerente' else []
        return {'perfil':perfil,'id':codigo,'clientes':clientes,'expected':sorted(resumo,key=lambda r:(r[0],r[1])),'fundRows':sorted(pos,key=lambda p:(p['investor'],p['month'],p['fund'])),'vinculos':links,'demonstracao':True}

@router.get('/{perfil}/{codigo}')
def dados_perfil(perfil:str,codigo:str):
    try: return carregar(perfil,codigo)
    except sqlite3.Error: raise HTTPException(503,'Banco multiperfil indisponível')
