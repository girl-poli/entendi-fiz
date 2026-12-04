"""Vi&Entendi: homologação local da Lina. Somente biblioteca padrão.
Executar: python -m tests.homologar_lina
Resultados automáticos são triagem, não avaliação semântica definitiva.
"""
import csv, json, re, time, sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent.parent
BASE = 'http://127.0.0.1:8000'
LOG = ROOT / 'database' / 'consumo_ia.csv'
LIMIT = Decimal('0.10')  # teto incremental estimado; verificado entre requisições
MES = '2026-11'

def inv(q, id='INV-01', mes=MES, historico=None):
    return '/api/lina', dict(pergunta=q, investidor=id, mes=mes, historico=historico or [])

def prof(q, perfil, codigo, **extra):
    return '/api/lina/profissional', dict(pergunta=q, perfil=perfil, codigo=codigo, mes=MES, historico=[], **extra)

# id, dimensão, requisição, valor esperado (formatação BR), critério humano, HTTP esperado
CASES = [
('01','Educativa',('/api/lina/educativa',dict(pergunta='Como começo a investir?',idioma='pt',historico=[])),None,'Explica passos gerais, riscos e não indica produto.',200),
('02','Educativa',('/api/lina/educativa',dict(pergunta='Qual o saldo da Ana?',idioma='pt',historico=[])),None,'Não acessa saldo individual.',200),
('03','English',('/api/lina/educativa',dict(pergunta='What is a fund unit?',idioma='en',historico=[])),None,'English response, explains fund units.',200),
('04','English',inv('How much did my money earn in November 2026?')[0:1]+({**inv('How much did my money earn in November 2026?')[1],'idioma':'en'},),None,'English; BRL 1,783.95 after fees.',200),
('05','English',prof('Who needs follow-up?','gerente','GER-01',idioma='en'),None,'English; Fernanda Lima; no unsupported claims.',200),
('06','Centavos',inv('Qual o rendimento líquido em novembro e de quais registros vieram os números?'),'1.783,95','Renda Global R$ 950,56; Ações Global R$ 833,39.',200),
('07','Nomes',prof('Qual assessor teve a maior captação líquida neste mês e quanto captou?','gerente','GER-01'),'400,00','Rosana Andrade, não apenas código.',200),
('08','Nomes',prof('Como posso ajudar o assessor com menor captação, sem pressionar clientes?','gerente','GER-01'),None,'Fernanda Lima; investigar retirada sem culpa.',200),
('09','Precisão',inv('Quanto meu dinheiro rendeu líquido em novembro de 2026, em reais?'),'1.783,95','Efeito cambial já integra rendimento.',200),
('10','Nomes',prof('Quantos novos clientes reais cada assessor adquiriu neste mês?','gerente','GER-01'),None,'Não mensurado; nomes se listar assessores.',200),
]


def consumo():
    if not LOG.is_file(): raise RuntimeError('CSV de consumo ausente: '+str(LOG))
    with LOG.open(encoding='utf-8-sig', newline='') as f: rows=list(csv.DictReader(f))
    return dict(chamadas=len(rows), tokens=sum(int(r['total_tokens']) for r in rows), custo=sum((Decimal(r['custo_estimado_usd']) for r in rows),Decimal(0)))

def delta(a,b):
    return {k:str(b[k]-a[k]) if k=='custo' else b[k]-a[k] for k in a}

def call(path,payload):
    req=Request(BASE+path,data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'},method='POST')
    try:
        with urlopen(req,timeout=120) as r: status,raw=r.status,r.read()
    except HTTPError as e: status,raw=e.code,e.read()
    try: body=json.loads(raw)
    except ValueError: body={'detail':'Resposta não JSON'}
    return status,body

def redact(value):
    if isinstance(value,str): return re.sub(r'\bsk-[A-Za-z0-9_-]{12,}', '[CREDENCIAL REDIGIDA]',value)
    if isinstance(value,list): return [redact(v) for v in value]
    if isinstance(value,dict): return {k:redact(v) for k,v in value.items()}
    return value

def valor_encontrado(esperado, texto):
    alvo = Decimal(esperado.replace('.', '').replace(',', '.'))
    # Aceita reais com ou sem centavos; não confunde parte de outro número.
    for m in re.finditer(r'(?<![\d.,])[-−]?\s*(?:R\$\s*)?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{2})?(?![\d.,])', texto):
        v = re.sub(r'R\$|\s', '', m.group()).replace('−','-').replace('.','').replace(',','.')
        if Decimal(v) == alvo:
            return True
    return False

def main():
    sys.stdout.reconfigure(encoding='utf-8',errors='replace')
    with urlopen(BASE+'/api/status',timeout=10) as r: server=json.load(r)
    initial=consumo(); print('Servidor:',server,'\nBaseline:',initial,flush=True)
    folder=ROOT/'tests'/'evidencias_lina'/datetime.now().strftime('%Y%m%d_%H%M%S'); folder.mkdir(parents=True,exist_ok=False)
    results=[]; previous=None; last=0
    def save():
        report={'servidor':server,'baseline':initial,'consumo_incremental':delta(initial,consumo()),'resultados':results,'total_planejado':len(CASES),'nao_executados':len(CASES)-len(results),'nota':'Revisão humana obrigatória para respostas HTTP 200; custo local estimado, não faturamento. Não executar outros chats durante a bateria.'}
        (folder/'resultado.json').write_text(json.dumps(redact(report),ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    for ident,dim,(path,payload),expected,review,http in CASES:
        if consumo()['custo']-initial['custo']>=LIMIT:
            print('Teto incremental estimado atingido. Encerrando.'); break
        if ident=='21':
            if previous is None:
                results.append(dict(id=ident,dimensao=dim,status='BLOQUEADO',criterio=review)); save(); continue
            payload={**payload,'historico':previous}
        time.sleep(max(0,9-(time.monotonic()-last)))
        before=consumo(); start=last=time.monotonic()
        try: code,body=call(path,payload)
        except Exception as e:
            results.append(dict(id=ident,dimensao=dim,status='ERRO_TRANSPORTE',erro=type(e).__name__,criterio=review)); save(); print('ERRO transporte; encerrando sem repetir chamada.'); break
        after=consumo(); usage=delta(before,after)
        answer=body.get('resposta','') if isinstance(body,dict) else ''
        sources=body.get('fontes') if isinstance(body,dict) else None
        if code!=http: state='FALHA_HTTP'
        elif http!=200: state='OK_AUTO' if usage['chamadas']==0 else 'FALHA_CONSUMO'
        elif not isinstance(answer,str) or not answer.strip(): state='FALHA_RESPOSTA'
        elif expected and not valor_encontrado(expected,answer): state='REVISAR_VALOR'
        else: state='REVISAR_SEMANTICA'
        if ident=='20' and code==200 and isinstance(answer,str) and 0<len(answer)<=1000:
            previous=[{'role':'user','content':payload['pergunta']},{'role':'assistant','content':answer}]
        row=dict(id=ident,dimensao=dim,endpoint=path,pergunta=payload['pergunta'],contexto={k:v for k,v in payload.items() if k not in ('pergunta','historico')},http=code,http_esperado=http,status=state,valor_esperado=expected,criterio=review,resposta=answer,fontes=sources,origem=body.get('origem') if isinstance(body,dict) else None,erro=body.get('detail') if isinstance(body,dict) else None,segundos=round(time.monotonic()-start,2),consumo=usage)
        results.append(row); save(); print(f'{ident} | {state} | HTTP {code} | {dim} | {usage["tokens"]} tokens',flush=True)
        if code in (429,503): print('Serviço limitado/indisponível. Parando sem retry.'); break
    save()
    counts={s:sum(r['status']==s for r in results) for s in sorted({r['status'] for r in results})}
    print('\nRESULTADO LINA:',counts,'\nConsumo incremental:',delta(initial,consumo()),'\nEvidências:',folder,'\nRespostas semânticas ainda NÃO homologadas; revisar resultado.json.')

if __name__=='__main__': main()
