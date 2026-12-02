
from decimal import Decimal, ROUND_HALF_UP
from backend.consultas import consultar
from ai.precisao import conciliar, centavos, reais


# ==================================================
# PRECISAO FINANCEIRA
# ==================================================

def numero(valor):
    return Decimal(str(valor))


def moeda(valor):
    return float(
        numero(valor).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )


def somar(dados, campo):
    return sum(
        (numero(r[campo]) for r in dados),
        Decimal("0")
    )


def conciliar_registro(r):
    return conciliar(
        r["Saldo inicial BRL"],
        r["Saldo final BRL"],
        r["Aportes BRL"],
        r["Resgates BRL"],
        r["Efeito ativo BRL"],
        r["Efeito câmbio BRL"],
        r["Taxas BRL"]
    )


def buscar_resumo(investidor, inicio, fim):

    return consultar(
        '''
        SELECT *
        FROM resumo
        WHERE Investidor = ?
          AND "Mês" BETWEEN ? AND ?
        ORDER BY "Mês"
        ''',
        (investidor, inicio, fim)
    )


# ==================================================
# 01 - COMPARAR INVESTIMENTOS
# ==================================================

def comparar_investimentos(investidor, inicio, fim):

    dados = consultar(
        '''
        SELECT p.*, a."Nome fictício" AS nome_ativo
        FROM posicoes p
        JOIN ativos a ON p.Ativo = a.ID
        WHERE p.Investidor = ?
          AND p."Mês" BETWEEN ? AND ?
        ORDER BY p."Mês", p.Ativo
        ''',
        (investidor, inicio, fim)
    )

    if not dados:
        return {"erro": "Periodo sem informacoes"}

    grupos = {}

    for linha in dados:

        grupos.setdefault(
            linha["Ativo"], []
        ).append(linha)

    ranking = []

    for ativo, registros in grupos.items():

        resultado = conciliar(
            registros[0]["Saldo inicial BRL"],
            registros[-1]["Saldo final BRL"],
            somar(registros, "Aporte BRL"),
            somar(registros, "Resgate BRL"),
            somar(registros, "Efeito ativo BRL"),
            somar(registros, "Efeito câmbio BRL"),
            somar(registros, "Taxas BRL")
        )

        ranking.append({
            "investimento": registros[0]["nome_ativo"],
            **resultado,
            "fontes": [
                r["ID posição"] for r in registros
            ]
        })

    ranking.sort(
        key=lambda x: x["resultado_liquido_BRL"],
        reverse=True
    )

    return {
        "investidor": investidor,
        "inicio": inicio,
        "fim": fim,
        "criterio": "Ganho em reais depois das taxas",
        "ranking": ranking
    }


# ==================================================
# 02 - RESUMO FINANCEIRO
# ==================================================

def resumo_financeiro(investidor, inicio, fim):

    dados = buscar_resumo(
        investidor, inicio, fim
    )

    if not dados:
        return {"erro": "Periodo sem informacoes"}

    resultado = conciliar(
        dados[0]["Saldo inicial BRL"],
        dados[-1]["Saldo final BRL"],
        somar(dados, "Aportes BRL"),
        somar(dados, "Resgates BRL"),
        somar(dados, "Efeito ativo BRL"),
        somar(dados, "Efeito câmbio BRL"),
        somar(dados, "Taxas BRL")
    )

    return {
        "investidor": investidor,
        "inicio": dados[0]["Mês"],
        "fim": dados[-1]["Mês"],
        "meses_consultados": len(dados),

        **resultado,

        "saldo_final_USD": moeda(
            dados[-1]["Saldo final USD"]
        ),

        "fontes": [
            r["IDs posições"] for r in dados
        ]
    }


# ==================================================
# 03 - HISTORICO FINANCEIRO
# ==================================================

def historico_financeiro(investidor, inicio, fim):

    dados = buscar_resumo(
        investidor, inicio, fim
    )

    if not dados:
        return {"erro": "Periodo sem informacoes"}

    historico = []

    for r in dados:

        resultado = conciliar_registro(r)

        historico.append({
            "mes": r["Mês"],
            **resultado,
            "rendimento_BRL": (
                resultado["resultado_liquido_BRL"]
            ),
            "fontes": r["IDs posições"]
        })

    return historico


# ==================================================
# 04 - MOVIMENTACOES FINANCEIRAS
# ==================================================

def consultar_movimentos(investidor, inicio, fim):

    dados = consultar(
        '''
        SELECT *
        FROM movimentos
        WHERE investidor = ?
          AND mes BETWEEN ? AND ?
        ORDER BY data, id
        ''',
        (investidor, inicio, fim)
    )

    for r in dados:

        for campo in ("valor_BRL", "tarifa_BRL"):

            if r.get(campo) is not None:
                r[campo] = moeda(r[campo])

    return dados


# ==================================================
# 05 - CONSULTA DE COTAS
# ==================================================

def consultar_cotas(investidor, mes):

    dados = consultar(
        '''
        SELECT
            p."ID posição" AS fonte,
            p."Mês" AS mes,
            a."Nome fictício" AS investimento,
            p."Cotas iniciais" AS cotas_iniciais,
            p."Cotas finais" AS cotas_finais,
            p."Preço inicial USD" AS preco_inicial_USD,
            p."Preço final USD" AS preco_final_USD,
            p."Saldo final BRL" AS saldo_final_BRL
        FROM posicoes p
        JOIN ativos a ON p.Ativo = a.ID
        WHERE p.Investidor = ?
          AND p."Mês" = ?
        ORDER BY p.Ativo
        ''',
        (investidor, mes)
    )

    for r in dados:

        r["saldo_final_BRL"] = moeda(
            r["saldo_final_BRL"]
        )

    return dados


# ==================================================
# 06 - RASTREABILIDADE DOS DADOS
# ==================================================

def consultar_origem(investidor, codigo):

    codigo = codigo.strip().upper()

    if codigo.startswith("POS-"):

        dados = consultar(
            '''
            SELECT p.*, a."Nome fictício" AS nome_ativo
            FROM posicoes p
            JOIN ativos a ON p.Ativo = a.ID
            WHERE p.Investidor = ?
              AND p."ID posição" = ?
            ''',
            (investidor, codigo)
        )

    elif codigo.startswith("COT-"):

        dados = consultar(
            '''
            SELECT *
            FROM cotacoes
            WHERE Investidor = ?
              AND "ID cotação" = ?
            ''',
            (investidor, codigo)
        )

    elif codigo.startswith("MOV-"):

        dados = consultar(
            '''
            SELECT *
            FROM movimentos
            WHERE investidor = ?
              AND id = ?
            ''',
            (investidor, codigo)
        )

    else:
        return {
            "erro": "Codigo nao reconhecido"
        }

    if not dados:
        return {
            "erro": "Registro nao encontrado"
        }

    resultado = {
        "codigo": codigo,
        "registros": dados
    }

    if codigo.startswith("POS-"):

        r = dados[0]

        resultado["valores_para_exibicao"] = conciliar(
            r["Saldo inicial BRL"],
            r["Saldo final BRL"],
            r["Aporte BRL"],
            r["Resgate BRL"],
            r["Efeito ativo BRL"],
            r["Efeito câmbio BRL"],
            r["Taxas BRL"]
        )

    return resultado


# ==================================================
# 07 - DICIONARIO FINANCEIRO
# ==================================================

def consultar_dicionario():

    return consultar(
        "SELECT * FROM dicionario"
    )


# ==================================================
# 08 - COMPARACAO ENTRE MESES
# ==================================================

def comparar_meses(investidor, inicio, fim, indicador):

    indicadores = {
        "rendimento": "resultado_liquido_BRL",
        "dolar": "efeito_dolar_BRL",
        "investimento": "efeito_investimento_BRL",
        "taxas": "taxas_BRL",
        "entradas": "investiu_BRL",
        "retiradas": "retirou_BRL",
        "saldo": "saldo_final_BRL"
    }

    if indicador not in indicadores:
        return {
            "erro": "Indicador indisponivel"
        }

    dados = buscar_resumo(
        investidor, inicio, fim
    )

    if not dados:
        return {
            "erro": "Periodo sem informacoes"
        }

    campo = indicadores[indicador]

    resultados = []

    for r in dados:

        conciliado = conciliar_registro(r)

        resultados.append({
            "mes": r["Mês"],
            "valor_BRL": conciliado[campo],
            "fontes": r["IDs posições"]
        })

    maior = max(
        resultados,
        key=lambda x: x["valor_BRL"]
    )

    menor = min(
        resultados,
        key=lambda x: x["valor_BRL"]
    )

    return {
        "indicador": indicador,
        "inicio": inicio,
        "fim": fim,
        "maior_valor": maior,
        "menor_valor": menor,
        "meses_analisados": len(resultados)
    }


# ==================================================
# VALIDACAO DOS EXTRATOS
# ==================================================

def validar_precisao():

    dados = consultar(
        '''
        SELECT *
        FROM resumo
        ORDER BY Investidor, "Mês"
        '''
    )

    aprovados = 0
    falhas = 0

    print("\nVALIDACAO DE PRECISAO FINANCEIRA\n")

    for r in dados:

        v = conciliar_registro(r)

        inicial = centavos(v["saldo_inicial_BRL"])
        final = centavos(v["saldo_final_BRL"])
        entradas = centavos(v["investiu_BRL"])
        retiradas = centavos(v["retirou_BRL"])
        rendimento = centavos(v["resultado_liquido_BRL"])

        efeito = centavos(v["efeito_investimento_BRL"])
        dolar = centavos(v["efeito_dolar_BRL"])
        taxas = centavos(v["taxas_BRL"])
        ajuste = centavos(v["ajuste_arredondamento_BRL"])

        original = centavos(r["Resultado líquido BRL"])

        saldo_ok = (
            inicial + entradas - retiradas
            + rendimento == final
        )

        componentes_ok = (
            efeito + dolar - taxas + ajuste
            == rendimento
        )

        # Tolerancia inicial para arredondamentos
        ajuste_ok = abs(ajuste) <= 3

        original_ok = abs(
            rendimento - original
        ) <= 3

        if (
            saldo_ok
            and componentes_ok
            and ajuste_ok
            and original_ok
        ):

            aprovados += 1
            situacao = "OK"

        else:

            falhas += 1
            situacao = "FALHA"

        print(
            f"{situacao} - "
            f"{r['Investidor']} | "
            f"{r['Mês']} | "
            f"Ajuste: R$ {reais(ajuste):.2f}"
        )

    print("\nRESULTADO FINAL")
    print(f"Extratos analisados: {len(dados)}")
    print(f"Extratos aprovados: {aprovados}")
    print(f"Falhas: {falhas}")

    return {
        "total": len(dados),
        "aprovados": aprovados,
        "falhas": falhas
    }


if __name__ == "__main__":

    resultado = validar_precisao()

    if resultado["falhas"] or resultado["total"] != 36:
        raise SystemExit(1)
