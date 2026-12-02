
from decimal import Decimal, ROUND_HALF_UP


def decimal(valor):
    return Decimal(str(valor))


def centavos(valor):
    return int(
        (decimal(valor) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def reais(valor_centavos):
    return float(
        Decimal(valor_centavos) / 100
    )


def conciliar(
    saldo_inicial,
    saldo_final,
    entradas,
    retiradas,
    efeito_investimento,
    efeito_dolar,
    taxas
):

    inicial = centavos(saldo_inicial)
    final = centavos(saldo_final)
    investiu = centavos(entradas)
    retirou = centavos(retiradas)

    investimento = centavos(efeito_investimento)
    dolar = centavos(efeito_dolar)
    custos = centavos(taxas)

    variacao = final - inicial

    rendimento = (
        variacao - investiu + retirou
    )

    ajuste = rendimento - (
        investimento + dolar - custos
    )

    return {
        "saldo_inicial_BRL": reais(inicial),
        "saldo_final_BRL": reais(final),
        "investiu_BRL": reais(investiu),
        "retirou_BRL": reais(retirou),
        "efeito_investimento_BRL": reais(investimento),
        "efeito_dolar_BRL": reais(dolar),
        "taxas_BRL": reais(custos),
        "variacao_saldo_BRL": reais(variacao),
        "resultado_liquido_BRL": reais(rendimento),
        "ajuste_arredondamento_BRL": reais(ajuste)
    }


if __name__ == "__main__":

    from backend.consultas import consultar
    import json

    dados = consultar(
        '''
        SELECT *
        FROM resumo
        WHERE Investidor = ?
          AND "Mês" = ?
        ''',
        ("INV-01", "2026-11")
    )

    registro = dados[0]

    resultado = conciliar(
        registro["Saldo inicial BRL"],
        registro["Saldo final BRL"],
        registro["Aportes BRL"],
        registro["Resgates BRL"],
        registro["Efeito ativo BRL"],
        registro["Efeito câmbio BRL"],
        registro["Taxas BRL"]
    )

    print("\nCONCILIACAO FINANCEIRA")
    print(json.dumps(
        resultado,
        ensure_ascii=False,
        indent=2
    ))
