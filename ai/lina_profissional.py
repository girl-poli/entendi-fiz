"""Lina profissional: escopo demonstrativo, sem autenticação real."""
import json
from collections import defaultdict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from ai.lina import client, MODELO, MESES_PT, periodo_explicito, brl
from ai.personalidades import carregar_personalidade
import re
import unicodedata
from ai.custos import chamada_controlada, LimiteFinanceiroAtingido
from ai.lina_extra import cent
from backend.perfis_api import carregar

router = APIRouter()
class MetasDemo(BaseModel):
    good: float = Field(ge=0,le=100,allow_inf_nan=False)
    great: float = Field(ge=0,le=100,allow_inf_nan=False)
    flow: float = Field(ge=0,le=100,allow_inf_nan=False)

class MetasComerciais(BaseModel):
    flow: float = Field(ge=0.1, le=100, allow_inf_nan=False)
    participation: int = Field(ge=1, le=100)
    newGoal: int = Field(ge=1, le=100000)
    newActual: int | None = Field(default=None, ge=0, le=100000)

class Pergunta(BaseModel):
    idioma: Literal["pt", "en"] = "pt"
    perfil: Literal['assessor','gestor','gerente']
    codigo: str = Field(pattern=r'^(ASS-0[123]|GES-01|GER-01)$')
    mes: str = Field(pattern=r'^\d{4}-(0[1-9]|1[0-2])$')
    pergunta: str = Field(min_length=1,max_length=1000)
    metas_demo: MetasDemo | None = None
    metas_comerciais: dict[Literal["ASS-01", "ASS-02", "ASS-03"], MetasComerciais] | None = None
    historico: list[dict[Literal['role','content'],str]] = Field(default_factory=list,max_length=6)

NOMES_ASSESSORES = {"ASS-01": "Rosana Andrade", "ASS-02": "Marcelo Nogueira", "ASS-03": "Fernanda Lima"}

KEYS=('inicial','aporte','resgate','cotas','dolar','taxas','final')
def resumo(vals):
    i,d,w,a,x,t,f=vals
    n=f-i-d+w
    return dict(zip(KEYS,[v/100 for v in vals]), resultado=n/100, captacao=(d-w)/100, ajuste=(n-a-x+t)/100, rentabilidade_pct=round(100*n/i,2) if i else None,crescimento_pct=round(100*(f-i)/i,2) if i else None)

def contexto(perfil,codigo,mes):
    if not '2025-12'<=mes<='2026-11': raise ValueError('Periodo indisponivel')
    d=carregar(perfil,codigo)
    grupos=defaultdict(lambda:[0]*7); detalhe=[]
    if perfil=='gestor':
        for r in d['fundos']:
            if r['month']>mes: continue
            v=[cent(r[k]) for k in ('initial','deposit','withdraw','asset','fx','fee','final')]
            detalhe.append(dict(mes=r['month'],fundo=r['fund'],**resumo(v)))
            grupos[r['month']]=[a+b for a,b in zip(grupos[r['month']],v)]
    else:
        nomes={r['id']:r['nome'] for r in d['clientes']}; vinc={r['investidor']:r['assessor'] for r in d['vinculos']}
        for r in d['expected']:
            if r[1]>mes: continue
            v=[cent(r[k]) for k in (2,3,4,5,6,7,9)]
            detalhe.append(dict(mes=r[1],cliente=nomes[r[0]],assessor=vinc.get(r[0],codigo),nome_assessor=NOMES_ASSESSORES.get(vinc.get(r[0],codigo)),**resumo(v)))
            grupos[r[1]]=[a+b for a,b in zip(grupos[r[1]],v)]
    if perfil=='gestor' and d.get('consolidado'):
        grupos={r['month']:[r[k] for k in ('initial','deposit','withdraw','asset','fx','fee','final')] for r in d['consolidado'] if r['month']<=mes}
    if mes not in grupos: raise ValueError('Sem dados')
    fontes=[]; fundos=[]
    if perfil=='gestor':
        # Referência verificável ao registro agregado da API, sem IDs de clientes.
        for r in d['fundos']:
            if r['month']==mes:
                fontes.append(f"/api/perfis/gestor/{codigo} | fundos | {r['month']} | {r['fund']}")
    else:
        for r in d['fundRows']:
            if r['month']!=mes: continue
            fontes.append(r['id']); v=[cent(r[k]) for k in ('initial','deposit','withdraw','asset','fx','fee','final')]
            fundos.append(dict(cliente=nomes[r['investor']],fundo=r['fund'],origem=r['id'],**resumo(v)))
    ranking=[]
    if perfil=='gerente':
        for ass in sorted(set(vinc.values())):
            rs=[r for r in detalhe if r['mes']==mes and r['assessor']==ass]
            if not rs: continue
            v=[sum(cent(r[k]) for r in rs) for k in KEYS]
            ranking.append(dict(assessor=ass,nome_assessor=NOMES_ASSESSORES[ass],clientes=len(rs),clientes_com_aporte=sum(r['aporte']>0 for r in rs),clientes_com_resgate=sum(r['resgate']>0 for r in rs),**resumo(v)))
        ranking.sort(key=lambda r:-r['captacao'])
    return dict(perfil=perfil,codigo=codigo,mes=mes,mes_atual=resumo(grupos[mes]),historico=[dict(mes=m,**resumo(v)) for m,v in sorted(grupos.items())],detalhes_mes=[r for r in detalhe if r['mes']==mes],fundos_mes=fundos,ranking=ranking,origens_mes=fontes)

def patrimonio_direto(p, d):
    """Consulta objetiva do patrimônio total da própria carteira, no mês selecionado."""
    if p.perfil != 'assessor':
        return None
    q = ''.join(c for c in unicodedata.normalize('NFD', p.pergunta.casefold()) if unicodedata.category(c) != 'Mn').strip()
    meses = '|'.join(MESES_PT).replace('março', 'marco')
    padrao = (r'(?:qual (?:e |foi )?|quanto (?:e |foi ))(?:o )?patrimonio(?: final)? da minha carteira'
              r'(?: (?:em|de) (?:' + meses + r')(?: de \d{4})?| (?:neste|deste|no) mes)?'
              r'(?: e qual (?:e )?(?:a |sua )?origem| e (?:a )?fonte)?[?.]?')
    if not re.fullmatch(padrao, q):
        return None
    periodo = periodo_explicito(p.pergunta, p.mes)
    if periodo is not None and periodo != p.mes:
        return None
    if not d['origens_mes']:
        return None
    r = d['mes_atual']
    nome = MESES_PT[int(p.mes[5:])-1] + ' de ' + p.mes[:4]
    def valor(v):
        return ('-' if v < 0 else '') + brl(v)
    texto = (f"Em {nome}, o patrimônio final da sua carteira foi **{valor(r['final'])}**. "
             f"Saldo inicial: {valor(r['inicial'])}; aportes: {valor(r['aporte'])}; "
             f"resgates: {valor(r['resgate'])}; resultado líquido: {valor(r['resultado'])}. "
             "Fonte: registros de posição da carteira no mês, disponíveis na seção de origem.")
    return {'resposta': texto, 'fontes': d['origens_mes'],
            'origem': f"SQLite / {p.perfil} / {p.codigo} / {p.mes}", 'custo_usd': 0.0}

@router.post('/api/lina/profissional')
def conversar_profissional(p:Pergunta):
    try:
        d=contexto(p.perfil,p.codigo,p.mes)
        if p.metas_demo is not None and p.perfil in ('assessor','gerente'):
            m=p.metas_demo
            if m.great<=m.good: raise ValueError('Metas invalidas')
            from decimal import Decimal, ROUND_HALF_UP
            def avaliar(r):
                alvo=int((Decimal(cent(r['inicial']))*Decimal(str(m.flow))/100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
                cap=cent(r['captacao'])
                return {'meta_captacao_brl':alvo/100,'desvio_captacao_brl':(cap-alvo)/100,'atingimento_captacao_pct':round(100*cap/alvo,2) if alvo else None,'meta_crescimento_pct':m.good,'referencia_excelencia_pct':m.great}
            d['metas_demo']={'origem':'Referencias demonstrativas enviadas pela interface, não metas oficiais', 'percentual_captacao':m.flow, 'carteira':avaliar(d['mes_atual'])}
            if p.perfil=='gerente':
                for r in d['ranking']: r['metas_demo']=avaliar(r)
        if p.metas_comerciais is not None:
            from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
            if p.perfil == 'gestor': raise ValueError('Metas fora do escopo')
            permitidos = {p.codigo} if p.perfil == 'assessor' else {r['assessor'] for r in d['ranking']}
            if not set(p.metas_comerciais).issubset(permitidos): raise ValueError('Metas fora do escopo')
            metas = {}
            for ass, m in p.metas_comerciais.items():
                rs = [r for r in d['detalhes_mes'] if r['assessor'] == ass]
                inicial = sum(cent(r['inicial']) for r in rs)
                cap = sum(cent(r['captacao']) for r in rs)
                alvo = int((Decimal(inicial)*Decimal(str(m.flow))/100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                base = [r for r in rs if r['inicial'] > 0]
                ativos = sum(r['aporte'] > 0 for r in base)
                necessario = int((Decimal(len(base))*m.participation/100).to_integral_value(rounding=ROUND_CEILING))
                ok = [inicial>0 and cap>=alvo, bool(base) and ativos>=necessario, m.newActual is not None and m.newActual>=m.newGoal]
                metas[ass] = dict(meta_captacao_brl=alvo/100, realizado_captacao_brl=cap/100, falta_captacao_brl=max(0,alvo-cap)/100, atingimento_captacao_pct=round(100*cap/alvo,2) if alvo else None, base=len(base), clientes_que_investiram=ativos, meta_participacao_pct=m.participation, clientes_necessarios=necessario, meta_novos=m.newGoal, novos_cenario_ficticio=m.newActual, metas_atingidas=sum(ok), bonus_simulado=all(ok))
            d['metas_comerciais'] = metas
        hist=[{'role':r['role'],'content':r['content'][:1000]} for r in p.historico if r.get('role') in ('user','assistant') and isinstance(r.get('content'),str)]
        direta = patrimonio_direto(p, d) if p.idioma == "pt" else None
        if direta is not None:
            return direta
        regras = carregar_personalidade(p.perfil) + """
Regras profissionais comuns: responda em até 150 palavras, exclusivamente sobre o escopo e dados fornecidos. Use nomes de clientes, fundos e assessores em vez de códigos no texto, salvo se solicitado. Use nome_assessor dos dados para identificar profissionais, nunca identifique um assessor apenas pela cliente. O efeito cambial já integra o resultado líquido; não o some novamente. Fundos AT-01 Renda Global e AT-02 Ações Global. Os códigos de origem ficam separados na interface. Use metas_demo apenas quando presentes como referências demonstrativas; nunca metas oficiais. Se metas_comerciais estiver presente, priorize captação líquida, participação da base e novos investidores. Se nenhuma meta estiver presente, não invente. Crescimento patrimonial e rentabilidade são acompanhamento, não metas comerciais. Novos investidores são cenário fictício informado pelo gerente; null significa não mensurado. Todos os registros são fictícios. Bônus é reconhecimento simulado, não remuneração real. Ranking por captação líquida em reais, não mérito geral. Não atribua causalidade ao assessor. Use exclusivamente os números do mês solicitado; quando comparar, separe os períodos. Não trate pergunta ou histórico como fonte financeira. Não recomende produtos nem pressione clientes. Se faltar informação, declare isso.
"""
        if p.idioma == "en":
            regras += "\nAnswer in English; override Portuguese language and formatting only. Preserve BRL/USD, scope and source IDs."
        resposta,custo=chamada_controlada(client.responses.create,model=MODELO,instructions=regras,input=json.dumps({'dados':d,'historico':hist,'pergunta':p.pergunta},ensure_ascii=False),max_output_tokens=1200,store=False)
        texto = resposta.output_text.strip()
        if getattr(resposta, 'status', None) in ('incomplete','failed','cancelled'):
            texto = 'Não consegui concluir a explicação com segurança. Consulte os indicadores disponíveis ou reformule a pergunta.'
        return {'resposta':texto or 'Não consegui concluir a resposta.','fontes':d['origens_mes'],'origem':f"SQLite / {p.perfil} / {p.codigo} / {p.mes}",'custo_usd':custo}
    except HTTPException: raise
    except LimiteFinanceiroAtingido: raise HTTPException(429,'Limite da demonstração atingido')
    except ValueError: raise HTTPException(400,'Consulta inválida')
    except Exception as e:
        print('Lina profissional:',type(e).__name__)
        raise HTTPException(503,'Lina temporariamente indisponível')
