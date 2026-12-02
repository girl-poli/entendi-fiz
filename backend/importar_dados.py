
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

ARQUIVO_EXCEL = BASE_DIR / "data" / "ViEntendi_base_V2.xlsx"
BANCO = BASE_DIR / "database" / "vi_entendi.db"

TABELAS = {
    "Investidores": "investidores",
    "Ativos": "ativos",
    "Cotacoes": "cotacoes",
    "Movimentos": "movimentos",
    "Posicoes": "posicoes",
    "Resumo": "resumo",
    "Dicionario": "dicionario"
}

BANCO.parent.mkdir(parents=True, exist_ok=True)

# Ler as tabelas de origem
dados = {
    tabela: pd.read_excel(ARQUIVO_EXCEL, sheet_name=aba)
    for aba, tabela in TABELAS.items()
}

# Importar para o SQLite
with sqlite3.connect(BANCO) as conexao:

    for tabela, df in dados.items():

        df.to_sql(
            tabela,
            conexao,
            if_exists="replace",
            index=False
        )

        print(f"OK - {tabela}: {len(df)} registros")

    print("\nConferencia do banco:")

    for tabela in TABELAS.values():

        total = conexao.execute(
            f'SELECT COUNT(*) FROM "{tabela}"'
        ).fetchone()[0]

        assert total == len(dados[tabela])

        print(f"{tabela}: {total} registros")

print("\nBanco criado com sucesso!")
print(f"Local: {BANCO}")
