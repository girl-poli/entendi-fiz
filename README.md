# Entendi&Fiz

**O mesmo dinheiro. Quatro maneiras de entender.**

HackLab Glina — Desafio 3 | Extrato que qualquer um entende

Frontend V56.7 · Backend distribuído na V56.4 (identificação interna V56.3)

O Entendi&Fiz transforma extratos de investimentos internacionais em uma experiência de compreensão financeira. Separa o efeito das cotas, do dólar, das taxas e das movimentações, permitindo que o investidor entenda o que aconteceu com seu dinheiro. A mesma base sustenta quatro jornadas de negócio e cinco contextos de atendimento da Lina.

## Experiência

| Jornada | Objetivo |
|---|---|
| Investidor | Entender saldo, rendimento e fatores de variação. |
| Assessor | Conhecer clientes, acompanhar metas e simular oportunidades. |
| Gestor de fundos | Analisar resultados agregados, fluxos e fatores financeiros. |
| Gerente de assessores | Acompanhar a equipe, metas e orientar desenvolvimento. |

A landing page oferece uma Lina educativa, sem acesso aos extratos. A interface possui opção PT/EN. Os dados são fictícios: cinco investidores, 60 resumos mensais, 120 posições e 139 movimentações, de dezembro de 2025 a novembro de 2026.

## Executar localmente

Pré-requisitos: Python compatível com as dependências instaladas, banco SQLite `database/vi_entendi.db` e credencial própria da API OpenAI para a Lina. Use o `requirements.txt` do repositório, se disponível; as dependências centrais incluem FastAPI, Uvicorn, Pydantic v2, python-dotenv e OpenAI. Pandas e openpyxl são necessários para a importação da planilha, não para a leitura do banco.

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Se o arquivo de dependências não existir, instale as dependências centrais em ambiente isolado e registre as versões efetivamente testadas antes da publicação. Configure localmente `.env` com `OPENAI_API_KEY` (não compartilhe a chave). O modelo configurado no código deve estar disponível para a conta utilizada.

```cmd
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --env-file .env --reload
```

Acesse http://127.0.0.1:8000/ . A URL local não é acessível aos jurados em outro computador.

## Documentação

- [Arquitetura](docs/arquitetura.md)
- [Metodologia financeira](docs/metodologia.md)
- [Governança da IA](docs/governanca.md)
- [Matriz de aderência](docs/aderencia.md)
- [Homologação](docs/homologacao.md)
- [Guia dos jurados](docs/guia-jurados.md)

## Limitações

Demonstração sem autenticação real; os perfis são selecionáveis. Não é serviço de investimento ou recomendação personalizada. As metas e simulações não representam captação confirmada. A homologação semântica das respostas da IA, a acessibilidade e a disponibilização externa ainda requerem confirmação. A compreensão em 30 segundos é objetivo de design, não resultado de estudo de usuários.
