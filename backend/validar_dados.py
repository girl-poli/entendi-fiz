
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
BANCO = BASE_DIR / "database" / "vi_entendi.db"

if not BANCO.is_file():
    raise FileNotFoundError(BANCO)

TESTES = {
    "Posicoes com ID duplicado ou ausente": """
        SELECT "ID posição"
        FROM posicoes
        GROUP BY "ID posição"
        HAVING COUNT(*) > 1
           OR "ID posição" IS NULL
    """,

    "Movimentos com ID duplicado ou ausente": """
        SELECT id
        FROM movimentos
        GROUP BY id
        HAVING COUNT(*) > 1 OR id IS NULL
    """,

    "Cotacoes com ID duplicado ou ausente": """
        SELECT "ID cotação"
        FROM cotacoes
        GROUP BY "ID cotação"
        HAVING COUNT(*) > 1
           OR "ID cotação" IS NULL
    """,

    "Movimentos sem posicao correspondente": """
        SELECT m.id
        FROM movimentos m
        LEFT JOIN posicoes p
          ON m.id_posicao = p."ID posição"
        WHERE p."ID posição" IS NULL
    """,

    "Posicoes sem cotacao correspondente": """
        SELECT p."ID posição"
        FROM posicoes p
        LEFT JOIN cotacoes c
          ON p."ID cotação" = c."ID cotação"
        WHERE c."ID cotação" IS NULL
    """,

    "Extratos mensais duplicados": """
        SELECT Investidor, "Mês"
        FROM resumo
        GROUP BY Investidor, "Mês"
        HAVING COUNT(*) > 1
    """,

    "Divergencias de conciliacao mensal": """
        SELECT Investidor, "Mês",
          ROUND(
            "Saldo final BRL" -
            (
                "Saldo inicial BRL"
                + "Aportes BRL"
                - "Resgates BRL"
                + "Resultado líquido BRL"
            ), 2
          ) AS divergencia
        FROM resumo
        WHERE divergencia IS NULL
           OR ABS(divergencia) > 0.01
    """
}

falhas = 0

with sqlite3.connect(BANCO) as conexao:

    for nome, consulta in TESTES.items():

        erros = conexao.execute(consulta).fetchall()

        if erros:
            falhas += 1
            print(f"ATENCAO - {nome}: {len(erros)}")
            for erro in erros:
                print("   ", erro)
        else:
            print(f"OK - {nome}")

print("\nRESULTADO DA VALIDACAO")

if falhas == 0:
    print("Todos os testes passaram!")
else:
    print(f"{falhas} testes precisam de revisao.")
