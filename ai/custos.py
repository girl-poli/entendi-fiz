
from pathlib import Path
from datetime import datetime
from threading import RLock
import csv

BASE_DIR = Path(__file__).resolve().parent.parent

LOG = BASE_DIR / "database" / "consumo_ia.csv"

# GPT-6 Luna - Standard
PRECO_ENTRADA = 0.10
PRECO_CACHE = 0.01
PRECO_SAIDA = 0.50

ORCAMENTO_USD = 5.00
LIMITE_PREVENTIVO = 4.00

# Margem preventiva por chamada
RESERVA_CHAMADA = 0.01

# Reserva para testes anteriores ao monitoramento
CONSUMO_ANTERIOR_ESTIMADO = 0.05

TRAVA = RLock()


class LimiteFinanceiroAtingido(Exception):
    pass


def registrar_consumo(usage):

    entrada = usage.input_tokens
    saida = usage.output_tokens

    detalhes = usage.input_tokens_details

    cache = (
        getattr(detalhes, "cached_tokens", 0)
        or 0
    )

    entrada_normal = max(0, entrada - cache)

    custo = (
        entrada_normal * PRECO_ENTRADA
        + cache * PRECO_CACHE
        + saida * PRECO_SAIDA
    ) / 1_000_000

    with TRAVA:

        LOG.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        novo = (
            not LOG.exists()
            or LOG.stat().st_size == 0
        )

        with open(
            LOG, "a", newline="", encoding="utf-8"
        ) as arquivo:

            escritor = csv.writer(arquivo)

            if novo:
                escritor.writerow([
                    "data",
                    "entrada",
                    "cache",
                    "saida",
                    "total_tokens",
                    "custo_estimado_usd"
                ])

            escritor.writerow([
                datetime.now().isoformat(),
                entrada,
                cache,
                saida,
                usage.total_tokens,
                f"{custo:.10f}"
            ])

    return custo


def consumo_acumulado():

    with TRAVA:

        if not LOG.exists():
            return 0.0

        with open(LOG, encoding="utf-8") as arquivo:

            return sum(
                float(r["custo_estimado_usd"])
                for r in csv.DictReader(arquivo)
            )


def consumo_para_controle():

    return (
        consumo_acumulado()
        + CONSUMO_ANTERIOR_ESTIMADO
    )


def verificar_orcamento():

    total = consumo_para_controle()

    if total + RESERVA_CHAMADA >= LIMITE_PREVENTIVO:

        raise LimiteFinanceiroAtingido(
            "Limite preventivo de consumo atingido."
        )

    return True


def chamada_controlada(funcao, **kwargs):

    with TRAVA:

        verificar_orcamento()

        resposta = funcao(**kwargs)

        custo = 0.0

        if resposta.usage:
            custo = registrar_consumo(
                resposta.usage
            )

        return resposta, custo


def mostrar_consumo():

    registrado = consumo_acumulado()
    total = consumo_para_controle()

    print("\nCONTROLE FINANCEIRO DA LINA")

    print(f"Orcamento: US$ {ORCAMENTO_USD:.2f}")

    print(
        f"Limite preventivo: "
        f"US$ {LIMITE_PREVENTIVO:.2f}"
    )

    print(
        f"Consumo registrado: "
        f"US$ {registrado:.6f}"
    )

    print(
        f"Reserva para testes anteriores: "
        f"US$ {CONSUMO_ANTERIOR_ESTIMADO:.2f}"
    )

    print(
        f"Saldo estimado para controle: "
        f"US$ {max(0, ORCAMENTO_USD - total):.6f}"
    )

    try:
        verificar_orcamento()
        print("Status: CONSULTAS LIBERADAS")

    except LimiteFinanceiroAtingido:
        print("Status: CONSULTAS BLOQUEADAS")


if __name__ == "__main__":

    mostrar_consumo()
