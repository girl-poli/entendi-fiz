
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
BANCO = BASE_DIR / "database" / "vi_entendi.db"


def consultar(sql, parametros=()):
    with sqlite3.connect(
        BANCO.as_uri() + "?mode=ro",
        uri=True
    ) as conexao:
        conexao.row_factory = sqlite3.Row
        registros = conexao.execute(
            sql, parametros
        ).fetchall()

        return [dict(r) for r in registros]


def listar_investidores():
    return consultar("SELECT * FROM investidores")


def consultar_extratos(investidor):
    return consultar(
        '''
        SELECT * FROM resumo
        WHERE Investidor = ?
        ORDER BY "Mês"
        ''',
        (investidor,)
    )


def consultar_posicoes(investidor):
    return consultar(
        '''
        SELECT * FROM posicoes
        WHERE Investidor = ?
        ORDER BY "Mês", Ativo
        ''',
        (investidor,)
    )


if __name__ == "__main__":
    print("INVESTIDORES:")
    for registro in listar_investidores():
        print(registro)

    print("\nEXEMPLOS DE EXTRATOS:")
    for registro in consultar(
        "SELECT * FROM resumo LIMIT 2"
    ):
        print(registro)
