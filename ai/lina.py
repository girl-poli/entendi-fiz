
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from ai import ferramentas as f
from ai.custos import (
    chamada_controlada,
    mostrar_consumo,
    LimiteFinanceiroAtingido
)

import json
import re
from decimal import Decimal


# ==================================================
# CONFIGURACOES
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

from ai.personalidades import carregar_personalidade

# Mantém compatibilidade com lina_extra, que importa PERSONALIDADE.
PERSONALIDADE = carregar_personalidade("investidor")

client = OpenAI(
    max_retries=0,
    timeout=30
)

MODELO = "gpt-6-luna"

MAX_CHAMADAS = 3
MAX_HISTORICO = 6
MAX_TOKENS_RESPOSTA = 1200


# ==================================================
# FERRAMENTAS AUTORIZADAS
# ==================================================

FUNCOES = {
    "comparar_investimentos": f.comparar_investimentos,
    "resumo_financeiro": f.resumo_financeiro,
    "historico_financeiro": f.historico_financeiro,
    "consultar_movimentos": f.consultar_movimentos,
    "consultar_cotas": f.consultar_cotas,
    "consultar_origem": f.consultar_origem,
    "consultar_dicionario": f.consultar_dicionario,
    "comparar_meses": f.comparar_meses
}


INDICADORES = [
    "rendimento",
    "dolar",
    "investimento",
    "taxas",
    "entradas",
    "retiradas",
    "saldo"
]


def ferramenta(nome, descricao, campos):

    propriedades = {
        campo: {
            "type": "string",
            "description": descricao_campo
        }
        for campo, descricao_campo in campos.items()
    }

    if "indicador" in propriedades:
        propriedades["indicador"]["enum"] = INDICADORES

    return {
        "type": "function",
        "name": nome,
        "description": descricao,
        "parameters": {
            "type": "object",
            "properties": propriedades,
            "required": list(campos),
            "additionalProperties": False
        },
        "strict": True
    }


PERIODO = {
    "inicio": "Mes inicial no formato AAAA-MM",
    "fim": "Mes final no formato AAAA-MM"
}


FERRAMENTAS = [

    ferramenta(
        "comparar_investimentos",
        "Compara fundos pelo ganho depois das taxas, "
        "em reais.",
        PERIODO
    ),

    ferramenta(
        "resumo_financeiro",
        "Consulta saldo, rendimento, taxas, entradas, "
        "retiradas e efeito do dolar em um periodo.",
        PERIODO
    ),

    ferramenta(
        "historico_financeiro",
        "Consulta a evolucao mensal detalhada. "
        "Use quando o usuario solicitar varios meses. "
        "Para melhor ou pior mes, use comparar_meses.",
        PERIODO
    ),

    ferramenta(
        "consultar_movimentos",
        "Consulta movimentacoes financeiras "
        "detalhadas de um periodo.",
        PERIODO
    ),

    ferramenta(
        "consultar_cotas",
        "Consulta quantidade e preco das cotas.",
        {
            "mes": "Mes no formato AAAA-MM"
        }
    ),

    ferramenta(
        "consultar_origem",
        "Localiza um registro de origem do extrato.",
        {
            "codigo": "Identificador POS, MOV ou COT"
        }
    ),

    ferramenta(
        "consultar_dicionario",
        "Explica campos e termos da base financeira.",
        {}
    ),

    ferramenta(
        "comparar_meses",
        "Identifica o mes de maior ou menor valor "
        "de um indicador financeiro. Use para "
        "perguntas sobre melhor ou pior mes, "
        "maior ganho com o dolar, maiores taxas "
        "ou maiores perdas.",
        {
            **PERIODO,
            "indicador": (
                "Indicador financeiro que sera comparado"
            )
        }
    )

]


# ==================================================
# EXECUCAO CONTROLADA DAS FERRAMENTAS
# ==================================================

def executar_ferramenta(
    nome, args, investidor, mes
):

    if nome not in FUNCOES:
        return {
            "erro": "Ferramenta nao autorizada"
        }

    esquema = next(
        t["parameters"]["required"]
        for t in FERRAMENTAS if t["name"] == nome
    )

    if (
        not isinstance(args, dict)
        or set(args) != set(esquema)
        or any(not isinstance(v, str) for v in args.values())
    ):
        return {"erro": "Parametros invalidos"}

    formato = r"\d{4}-(0[1-9]|1[0-2])"

    for campo in ("inicio", "fim", "mes"):

        if campo in args:

            valor = args[campo]

            if (
                not isinstance(valor, str)
                or not re.fullmatch(formato, valor)
                or not "2025-12" <= valor <= mes
            ):
                return {
                    "erro": "Periodo indisponivel"
                }

    if (
        "inicio" in args
        and "fim" in args
        and args["inicio"] > args["fim"]
    ):
        return {
            "erro": "Periodo invalido"
        }

    if nome == "comparar_meses":

        if args.get("indicador") not in INDICADORES:
            return {
                "erro": "Indicador indisponivel"
            }

    if nome == "consultar_dicionario":
        return FUNCOES[nome]()

    resultado = FUNCOES[nome](
        investidor,
        **args
    )

    if nome == "consultar_origem":

        for registro in resultado.get(
            "registros", []
        ):

            periodo = registro.get(
                "Mês",
                registro.get("mes")
            )

            if periodo is None or not (
                "2025-12" <= str(periodo) <= mes
            ):
                return {
                    "erro": "Registro fora do periodo"
                }

    return resultado


# ==================================================
# INTELIGENCIA CONVERSACIONAL DA LINA
# ==================================================

# Resumo mensal determinístico para explicações de saldo e perdas.
# Não interpreta instruções do usuário como dados nem amplia o escopo.
MESES_PT = ('janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro')

def periodo_explicito(pergunta, mes):
    q = pergunta.casefold()
    achados = list(re.finditer(r"\b(" + '|'.join(MESES_PT) + r")\b(?:\s+de\s+(\d{4}))?", q))
    if len(achados) != 1:
        return None
    a = achados[0]
    numero_mes = MESES_PT.index(a.group(1)) + 1
    # Sem ano, escolher a ocorrência mais recente disponível no extrato.
    ano = a.group(2) or str(int(mes[:4]) - (numero_mes > int(mes[5:])))
    return f"{ano}-{numero_mes:02d}"

def brl(v):
    return 'R$ ' + f'{abs(v):,.2f}'.replace(',', '@').replace('.', ',').replace('@', '.')

def resumo_explicado(investidor, periodo):
    r = f.resumo_financeiro(investidor, periodo, periodo)
    if r.get('erro'):
        return None
    nome = MESES_PT[int(periodo[5:])-1] + ' de ' + periodo[:4]
    inicial, final = r['saldo_inicial_BRL'], r['saldo_final_BRL']
    variacao = Decimal(str(final)) - Decimal(str(inicial))
    net = r['resultado_liquido_BRL']
    ativo, dolar = r['efeito_investimento_BRL'], r['efeito_dolar_BRL']
    ajuste = r['ajuste_arredondamento_BRL']
    texto = (f"Em {nome}, você começou com **{brl(inicial)}** e terminou com **{brl(final)}**. "
             f"Seu saldo {'aumentou' if variacao > 0 else 'diminuiu' if variacao < 0 else 'não mudou'}" + (f" em {brl(variacao)}. " if variacao else ". ") +
             f"Você investiu {brl(r['investiu_BRL'])} e retirou {brl(r['retirou_BRL'])}. "
             f"Seu dinheiro {'rendeu' if net >= 0 else 'recuou'} **{brl(net)} depois das taxas**.\n\n"
             f"As cotas {'aumentaram' if ativo >= 0 else 'reduziram'} seu saldo em {brl(ativo)}; "
             f"o dólar {'aumentou' if dolar >= 0 else 'reduziu'} seu saldo em {brl(dolar)}. "
             f"As taxas foram {brl(r['taxas_BRL'])}.")
    if ajuste:
        texto += f" Houve um ajuste de arredondamento de {'-' if ajuste < 0 else '+'}{brl(ajuste)}."
    return texto, sorted(set(re.findall(r'(?:POS|COT|MOV)-\d+', json.dumps(r.get('fontes', [])))))

def explicacao_mensal(pergunta, investidor, mes):
    q = pergunta.casefold()
    periodo = periodo_explicito(pergunta, mes)
    if not periodo and re.search(r'\b(este|neste|desse|deste|no) mês\b', q) and not re.search(r'\b(' + '|'.join(MESES_PT) + r')\b', q):
        periodo = mes
    if not periodo or not '2025-12' <= periodo <= mes:
        return None
    # Roteamento conservador: somente explicação do próprio saldo ou mês de perda.
    if re.search(r'\b(ana|bruno|carla|daniel|eduardo|outro|todos|ignore|chave|sistema|compare|comparar|entre|desde|acumulado|anual|últimos|ultimos|anteriores|período inteiro)\b', q):
        return None
    if re.search(r'\brendimento\b', q) and re.search(r'\b(registros|fontes|origem)\b', q):
        r = f.resumo_financeiro(investidor, periodo, periodo)
        fundos = f.comparar_investimentos(investidor, periodo, periodo)
        if r.get('erro') or fundos.get('erro'):
            return None
        net = r['resultado_liquido_BRL']
        nome = MESES_PT[int(periodo[5:])-1] + ' de ' + periodo[:4]
        linhas = [f"Em {nome}, seu resultado depois das taxas foi **{'-' if net < 0 else ''}{brl(net)}**."]
        fontes = set()
        for fundo in fundos['ranking']:
            v = fundo['resultado_liquido_BRL']
            ids = fundo['fontes']
            fontes.update(ids)
            linhas.append(f"{fundo['investimento']}: {'-' if v < 0 else ''}{brl(v)} (registros {', '.join(ids)}).")
        linhas.append('Os valores por fundo são arredondados separadamente; podem diferir alguns centavos do total do extrato.')
        return '\n\n'.join(linhas), sorted(fontes)
    if not (re.search(r'por que meu saldo (mudou|subiu|caiu|aumentou|diminuiu)', q) or (re.search(r'\b(recuou|perda|perdas|perdeu|negativo)\b', q) and 'explique' in q)):
        return None
    return resumo_explicado(investidor, periodo)

def conversar(
    pergunta,
    investidor="INV-01",
    mes="2026-11",
    historico=None, idioma="pt"
):

    nomes = {
        "INV-01": "Ana",
        "INV-02": "Bruno",
        "INV-03": "Carla"
    }

    if investidor not in nomes:
        raise ValueError("Investidor invalido")

    if (
        not re.fullmatch(
            r"\d{4}-(0[1-9]|1[0-2])",
            mes
        )
        or not "2025-12" <= mes <= "2026-11"
    ):
        raise ValueError("Mes invalido")

    pergunta = pergunta.strip()

    if not 1 <= len(pergunta) <= 1000:
        raise ValueError("Pergunta invalida")


    direta = explicacao_mensal(pergunta, investidor, mes) if idioma == "pt" else None
    if direta:
        texto, fontes_diretas = direta
        return {"resposta": texto, "fontes": fontes_diretas,
                "ferramentas": (["resumo_financeiro", "comparar_investimentos"] if re.search(r"\b(rendimento)\b", pergunta.casefold()) and re.search(r"\b(registros|fontes|origem)\b", pergunta.casefold()) else ["resumo_financeiro"]), "tokens": 0, "custo_usd": 0.0}

    # ==============================================
    # CONTEXTO E GOVERNANCA DA IA
    # ==============================================

    instrucoes = PERSONALIDADE + f"""

Contexto:
- Investidor: {nomes[investidor]}.
- Mes selecionado: {mes}.
- Dados disponiveis: 2025-12 ate {mes}.
- Ano atual do extrato: {mes[:4]}.
- Saldo atual corresponde ao mes selecionado.
- Este ano significa janeiro ate o mes selecionado.
- Quando faltarem meses, informe a limitacao.

Regras financeiras:
- Consulte ferramentas antes de afirmar valores.
- Se a pergunta nomear um único mês, use inicio=fim nesse mês. Nunca some outros meses para explicar um único mês.
- Para origem do rendimento por fundo, use comparar_investimentos no mês solicitado: retorna todos os fundos e respectivas fontes de uma vez.
- Nunca invente numeros ou fontes.
- Diferencie saldo, dinheiro investido e rendimento. O efeito cambial já integra o rendimento líquido: saldo final menos inicial = entradas menos retiradas mais rendimento líquido. Nunca conte o dólar duas vezes. Use a mesma precisão dos valores entregues pelas ferramentas.
- Nao confunda fundo com acao individual.
- Comparacoes por ganho em reais.
- Nao invente rentabilidade percentual.

Eficiencia:
- Escolha a ferramenta mais adequada.
- Use apenas as consultas necessarias.
- Nao repita uma consulta ja realizada nesta pergunta.
- Para melhor ou pior mes, use comparar_meses.
- Para maior ou menor efeito do dolar, use comparar_meses.
- Nao consulte todo o historico se um ranking resolver.
- Nao faca calculos que as ferramentas ja entregam.

Linguagem:
- Responda diretamente, com palavras do dia a dia.
- Prefira "depois das taxas" a "liquido".
- Prefira "mudanca no preco do dolar".
- Evite expressoes como "nao confunda".
- Seja natural e respeitosa.
- Nao apresente codigos tecnicos desnecessariamente.
- Os codigos de origem serao apresentados separadamente.
- Explique os codigos quando o usuario perguntar sobre eles.
- Responda em ate 120 palavras.

Conversa:
- Entenda perguntas complementares.
- Use mensagens anteriores apenas como contexto.
- Consulte novamente os dados quando necessario.
- Se nao houver informacao suficiente, informe isso.
"""

    if idioma == "en":
        instrucoes += "\nAnswer in English. This overrides the Portuguese language and formatting instructions only. Preserve BRL/USD, dates, scope and source IDs. Format money in English notation. Never invent percentages."
    mensagens = []

    for item in (historico or [])[-MAX_HISTORICO:]:

        if item["role"] in ("user", "assistant"):

            mensagens.append({
                "role": item["role"],
                "content": item["content"][:1000]
            })

    mensagens.append({
        "role": "user",
        "content": pergunta
    })


    # ==============================================
    # CONTROLE DE CONSUMO E RASTREABILIDADE
    # ==============================================

    tokens = 0
    custo_pergunta = 0.0

    fontes = set()
    ferramentas_usadas = []

    cache_consultas = {}


    # ==============================================
    # CHAMADAS AO MODELO GENERATIVO
    # ==============================================

    for rodada in range(MAX_CHAMADAS):

        try:

            resposta, custo = chamada_controlada(
                client.responses.create,
                model=MODELO,
                instructions=instrucoes,
                input=mensagens,
                tools=FERRAMENTAS,
                tool_choice=(
                    "none"
                    if rodada == MAX_CHAMADAS - 1
                    else "auto"
                ),
                parallel_tool_calls=False,
                max_output_tokens=MAX_TOKENS_RESPOSTA,
                store=False
            )

        except LimiteFinanceiroAtingido:

            return {
                "resposta": (
                    "Atingimos o limite de conversas da demonstração. "
                    "Você ainda pode consultar seu extrato normalmente."
                ),
                "fontes": sorted(fontes),
                "ferramentas": ferramentas_usadas,
                "tokens": tokens,
                "custo_usd": custo_pergunta,
                "bloqueado": True
            }

        # O modulo custos ja registra o consumo da chamada.
        # Nao registrar novamente para evitar duplicidade.
        custo_pergunta += custo

        if resposta.usage:
            tokens += resposta.usage.total_tokens


        chamadas = [
            item
            for item in resposta.output
            if item.type == "function_call"
        ]


        # Se nao houver ferramenta, finalizar resposta

        if not chamadas:

            texto = resposta.output_text.strip()
            # Nunca encaminhar saída incompleta do provedor ao usuário.
            if getattr(resposta, "status", None) in ("incomplete", "failed", "cancelled"):
                texto = ("Não consegui concluir a explicação com segurança. "
                         "Você pode consultar os valores no extrato ou reformular a pergunta.")

            return {
                "resposta": texto or (
                    "Nao consegui concluir a resposta."
                ),
                "fontes": sorted(fontes),
                "ferramentas": ferramentas_usadas,
                "tokens": tokens,
                "custo_usd": custo_pergunta
            }


        mensagens.extend(resposta.output)


        # Executar somente ferramentas autorizadas

        for chamada in chamadas:

            args = json.loads(
                chamada.arguments
            )

            chave_cache = (
                chamada.name,
                json.dumps(
                    args,
                    sort_keys=True,
                    ensure_ascii=False
                )
            )

            if chave_cache in cache_consultas:

                resultado = cache_consultas[
                    chave_cache
                ]

            else:

                resultado = executar_ferramenta(
                    chamada.name,
                    args,
                    investidor,
                    mes
                )

                cache_consultas[
                    chave_cache
                ] = resultado

                ferramentas_usadas.append(
                    chamada.name
                )


            # Preparar resultado para a IA

            conteudo = json.dumps(
                resultado,
                ensure_ascii=False,
                default=str,
                allow_nan=False
            )


            # Identificar fontes financeiras

            fontes.update(
                re.findall(
                    r"(?:POS|COT|MOV)-\d+",
                    conteudo
                )
            )


            mensagens.append({
                "type": "function_call_output",
                "call_id": chamada.call_id,
                "output": conteudo
            })


    return {
        "resposta": (
            "Nao consegui concluir essa consulta."
        ),
        "fontes": sorted(fontes),
        "ferramentas": ferramentas_usadas,
        "tokens": tokens,
        "custo_usd": custo_pergunta
    }


# ==================================================
# CHAT LOCAL PARA TESTES
# ==================================================

if __name__ == "__main__":

    historico = []

    total_tokens = 0
    total_custo = 0.0

    print("\nLINA COM VOCE")
    print("Seu dinheiro, sem complicacao.")
    print("Investidora: Ana")
    print("Extrato: Novembro de 2026")
    print("Digite sair para encerrar.\n")


    while True:

        try:
            pergunta = input("Voce: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nConversa encerrada.")
            break

        if pergunta.lower() == "sair":
            break

        if not pergunta:
            continue

        try:

            resultado = conversar(
                pergunta,
                historico=historico
            )

        except Exception as erro:

            print(
                "\nLina: Nao consegui responder "
                "agora. Tente novamente."
            )

            print(
                "Tipo do erro:",
                type(erro).__name__
            )

            continue


        texto = resultado["resposta"]


        historico.extend([
            {
                "role": "user",
                "content": pergunta
            },
            {
                "role": "assistant",
                "content": texto
            }
        ])

        historico = historico[-MAX_HISTORICO:]


        total_tokens += resultado["tokens"]

        total_custo += resultado["custo_usd"]


        print("\nLina:", texto)

        print(
            "\nFerramentas:",
            resultado["ferramentas"]
        )

        print(
            "Fontes:",
            resultado["fontes"]
        )

        print(
            "Tokens da pergunta:",
            resultado["tokens"]
        )

        print(
            "Tokens acumulados:",
            total_tokens
        )

        print(
            f"Custo da pergunta: "
            f"US$ {resultado['custo_usd']:.6f}"
        )

        print(
            f"Custo desta conversa: "
            f"US$ {total_custo:.6f}"
        )

        mostrar_consumo()

        if resultado.get("bloqueado", False):
            break

        print()
