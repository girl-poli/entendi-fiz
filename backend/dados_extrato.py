"""Adaptador de leitura do SQLite para o extrato V47.4 (dados fictícios)."""
from pathlib import Path
import sqlite3
import json
from fastapi import APIRouter, HTTPException

router = APIRouter()
BANCO = Path(__file__).resolve().parent.parent / 'database' / 'vi_entendi.db'


def carregar_dados(banco=BANCO):
    # Somente leitura; a mesma base usada pela Lina.
    with sqlite3.connect(Path(banco).resolve().as_uri() + '?mode=ro', uri=True) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('BEGIN')
        positions = [dict(r) for r in conn.execute('''
            SELECT p."ID posição" AS id, p.Investidor AS investor,
                   p."Mês" AS month, p.Ativo AS asset, p."ID cotação" AS quote,
                   p."Cotas iniciais" AS qty, c."Cota inicial USD" AS p0,
                   c."Cota final USD" AS p1, c."FX inicial BRL/USD" AS fx0,
                   c."FX final BRL/USD" AS fx1
            FROM posicoes p JOIN cotacoes c ON p."ID cotação" = c."ID cotação"
              AND p.Investidor = c.Investidor AND p.Ativo = c.Ativo AND p."Mês" = c."Mês"
            ORDER BY p."ID posição"
        ''')]
        moves = [dict(r) for r in conn.execute('''SELECT id, investidor, perfil, data, mes, tipo, ativo,
            quantidade, preco_unitario, moeda, cambio_aplicado, tarifa_BRL, valor_BRL, id_posicao
            FROM movimentos ORDER BY id''')]
        expected = [list(r) for r in conn.execute('''SELECT Investidor, "Mês", "Saldo inicial BRL",
            "Aportes BRL", "Resgates BRL", "Efeito ativo BRL", "Efeito câmbio BRL", "Taxas BRL",
            "Resultado líquido BRL", "Saldo final BRL", "Saldo final USD", "Diferença BRL"
            FROM resumo ORDER BY Investidor, "Mês"''')]
    return {'positions': positions, 'moves': moves, 'expected': expected}


def dados_extrato():
    try:
        return carregar_dados()
    except sqlite3.Error:
        raise HTTPException(status_code=503, detail='Dados do extrato indisponíveis')


def dados_extrato_completo():
    try:
        dados = carregar_dados()
        with sqlite3.connect(BANCO.resolve().as_uri() + '?mode=ro', uri=True) as conn:
            conn.execute('BEGIN')
            dados['positions'].extend(json.loads(r[0]) for r in conn.execute('SELECT payload FROM demo_extrato_posicoes ORDER BY id'))
            dados['moves'].extend(json.loads(r[0]) for r in conn.execute('SELECT payload FROM demo_extrato_movimentos ORDER BY id'))
            dados['expected'].extend(list(r) for r in conn.execute('SELECT investidor,mes,inicial,aporte,resgate,efeito_ativo,efeito_cambio,taxa,resultado,final,final_usd,diferenca FROM demo_resumo_extra ORDER BY investidor,mes'))
        if len(dados['positions']) != 120 or len(dados['expected']) != 60:
            raise ValueError('Base incompleta')
        return dados
    except (sqlite3.Error, ValueError) as erro:
        raise HTTPException(status_code=503, detail='Extrato ampliado indisponível; execute a migração complementar.') from erro


@router.get('/api/dados-extrato-completo/{investidor}')
def extrato_por_investidor(investidor: str):
    # Identidade escolhida na demonstração, não autenticada.
    if investidor not in {f'INV-0{i}' for i in range(1, 6)}:
        raise HTTPException(404, 'Investidor inexistente')
    dados = dados_extrato_completo()
    pos = [p for p in dados['positions'] if p['investor'] == investidor]
    ids = {p['id'] for p in pos}
    moves = [m for m in dados['moves'] if m['investidor'] == investidor and m['id_posicao'] in ids]
    expected = [r for r in dados['expected'] if r[0] == investidor]
    if len(pos) != 24 or len(ids) != 24 or len(expected) != 12:
        raise HTTPException(503, 'Extrato individual incompleto')
    return {'positions': pos, 'moves': moves, 'expected': expected}
