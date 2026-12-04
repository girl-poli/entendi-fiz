# Entendi&Fiz

**O mesmo dinheiro. Quatro maneiras de entender.**

HackLab Glina — Desafio 3 | Extrato que qualquer um entende

Frontend V56.10 · Backend V56.8

O Entendi&Fiz transforma extratos de investimentos internacionais em uma experiência de compreensão financeira. Separa o efeito das cotas, do dólar, das taxas e das movimentações, permitindo que o investidor entenda o que aconteceu com seu dinheiro. A mesma base sustenta quatro jornadas de negócio e cinco contextos de atendimento da Lina.

## Acesso à solução

- [Aplicação web](https://entendifiz.zrti.tech) — endereço informado para a entrega; validação externa pendente.
- [Vídeo pitch](https://www.youtube.com/watch?v=ab1uJvGn4Ds)

## Experiência

| Público | Jornada | Objetivo |
|---|---|---|
| Externo | Investidor | Entender saldo, rendimento e fatores de variação. |
| Interno | Assessor | Conhecer clientes, acompanhar metas e simular oportunidades. |
| Interno | Gestor de fundos | Analisar resultados agregados, fluxos e fatores financeiros. |
| Interno | Gerente de assessores | Acompanhar a equipe, metas e orientar desenvolvimento. |

A landing page oferece uma Lina educativa, sem acesso aos extratos. A interface possui opção PT/EN. Os dados são fictícios: cinco investidores, 60 resumos mensais, 120 posições e 139 movimentações, de dezembro de 2025 a novembro de 2026.

## Validação

- 60/60 extratos conciliados na base demonstrativa.
- 36 cenários de IA executados: 26 na V56.3 e 10 na V56.8. Os dez cenários complementares atenderam aos critérios na revisão assistida das respostas.
- 107.765 tokens e US$ 0,00962578 de custo incremental estimado nas duas baterias.
- [Relatório inicial](docs/evidencias/lina_v563.json), [relatório complementar](docs/evidencias/lina_v568.json) e [reconciliação](docs/evidencia_reconciliacao.csv).

## Executar localmente

Pré-requisitos: Python compatível com as dependências instaladas, banco SQLite `database/vi_entendi.db` e credencial própria da API OpenAI para a Lina. Use o `requirements.txt` do repositório; as dependências centrais incluem FastAPI, Uvicorn, Pydantic v2, python-dotenv e OpenAI. Pandas e openpyxl são necessários para a importação da planilha, não para a leitura do banco.

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Configure localmente `.env` com `OPENAI_API_KEY` (não compartilhe a chave). O modelo configurado no código deve estar disponível para a conta utilizada.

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
- [Checklist de publicação](docs/publicacao.md)

## Limitações

Demonstração sem autenticação real; os perfis são selecionáveis. Não é serviço de investimento ou recomendação personalizada. As metas e simulações não representam captação confirmada. Os dez cenários complementares da IA na V56.8 foram aprovados na revisão assistida dos relatórios. A bateria original de 26 cenários foi executada na V56.3; não constitui reteste integral da versão final. A acessibilidade e a disponibilização externa ainda requerem confirmação. A compreensão em 30 segundos é objetivo de design, não resultado de estudo de usuários.
