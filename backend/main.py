from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.consultas import (
    listar_investidores,
    consultar_extratos,
    consultar_posicoes
)
from backend.dados_extrato import router as dados_router
from backend.perfis_api import router as perfis_router
from backend.seguranca import ProtecaoDemo

from ai.lina import conversar
from ai.lina_extra import conversar_extra
from ai.custos import LimiteFinanceiroAtingido


# ==================================================
# CONFIGURACAO DA APLICACAO
# ==================================================

app = FastAPI(
    title="Entendi&Fiz",
    version="0.56.8",
    description=(
        "API financeira e inteligencia "
        "generativa do Entendi&Fiz"
    )
)

app.add_middleware(ProtecaoDemo)

BASE_DIR = Path(__file__).resolve().parent.parent


# ==================================================
# MODELOS DE COMUNICACAO COM A LINA
# ==================================================

class Mensagem(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=1000
    )


class PerguntaLina(BaseModel):
    idioma: Literal["pt", "en"] = "pt"

    pergunta: str = Field(
        min_length=1,
        max_length=1000
    )

    investidor: Literal[
        "INV-01", "INV-02", "INV-03", "INV-04", "INV-05"
    ]

    mes: str = Field(
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$"
    )

    historico: list[Mensagem] = Field(
        default_factory=list,
        max_length=6
    )


# ==================================================
# FRONTEND
# ==================================================

@app.get("/")
def home():

    return FileResponse(
        BASE_DIR / "frontend" / "index.html",
        headers={"Cache-Control": "no-store"}
    )


@app.get("/gestao")
def gestao():

    return FileResponse(
        BASE_DIR / "frontend" / "gestao.html",
        headers={"Cache-Control": "no-store"}
    )


# ==================================================
# STATUS DA APLICACAO
# ==================================================

@app.get("/api/status")
def status():

    return {
        "projeto": "Entendi&Fiz",
        "versao": "V56.8",
        "status": "online"
    }


# ==================================================
# APIS FINANCEIRAS
# ==================================================

@app.get("/api/investidores")
def investidores():

    return listar_investidores()


@app.get("/api/extratos/{investidor}")
def extratos(investidor: str):

    dados = consultar_extratos(investidor)

    if not dados:

        raise HTTPException(
            status_code=404,
            detail="Investidor ou extrato nao encontrado"
        )

    return dados


@app.get("/api/posicoes/{investidor}")
def posicoes(investidor: str):

    dados = consultar_posicoes(investidor)

    if not dados:

        raise HTTPException(
            status_code=404,
            detail="Investimentos nao encontrados"
        )

    return dados


# ==================================================
# API DE INTELIGENCIA GENERATIVA
# ==================================================

@app.post("/api/lina")
def conversar_com_lina(dados: PerguntaLina):

    if not "2025-12" <= dados.mes <= "2026-11":

        raise HTTPException(
            status_code=400,
            detail="Periodo indisponivel"
        )

    try:

        funcao = conversar_extra if dados.investidor in ("INV-04", "INV-05") else conversar
        resultado = funcao(
            pergunta=dados.pergunta,
            idioma=dados.idioma,
            investidor=dados.investidor,
            mes=dados.mes,
            historico=[
                mensagem.model_dump()
                for mensagem in dados.historico
            ]
        )

        return resultado

    except LimiteFinanceiroAtingido:

        raise HTTPException(
            status_code=429,
            detail=(
                "Atingimos o limite de conversas "
                "da demonstracao. Voce ainda pode "
                "consultar seu extrato normalmente."
            )
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Dados da consulta invalidos"
        )

    except Exception as erro:

        print(
            "Erro na Lina:",
            type(erro).__name__
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "A Lina esta temporariamente "
                "indisponivel. Tente novamente."
            )
        )


# ==================================================
# REGISTRO DAS APIS COMPLEMENTARES
# ==================================================

app.include_router(dados_router)
app.include_router(perfis_router)

from ai.lina_profissional import router as lina_prof_router
app.include_router(lina_prof_router)

from ai.lina_educativa import router as lina_educativa_router
app.include_router(lina_educativa_router)
