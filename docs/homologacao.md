# Evidências de homologação

## Execução local informada pela responsável

Em 04/12/2026, `python -m backend.validar_dados` aprovou os sete testes de integridade da base original. `python -m ai.ferramentas` aprovou 36/36 extratos, com ajuste máximo de um centavo e zero falhas. `python -m ai.custos` reportou consumo estimado de USD 0,029477, reserva de USD 0,05 e consultas liberadas. Esses resultados foram informados pelo console da responsável.

## Conferência independente do banco anexado

Nesta etapa foi consultado o SQLite em modo somente leitura: 60 resumos únicos, 120 posições e 139 movimentos. A reconciliação em centavos obteve **60/60 aprovados**, usando tolerância de até três centavos para ajuste e diferença em relação ao resultado de origem. Máximo observado: 1 centavo(s) de ajuste e 1 centavo(s) de diferença da fonte. O CSV [evidencia_reconciliacao.csv](evidencia_reconciliacao.csv) contém os 60 registros e resultados. Não houve chamada externa à IA.

## Pendências de homologação

- Verificar as cinco Linas com chamadas reais, respostas em ambos os idiomas e tentativas de extrapolação de escopo.
- Conferir cálculos por fundo, continuidade das posições e todos os gráficos após alternar mês e perfil.
- Testar dados faltantes e duplicados em cópia isolada.
- Verificar navegação móvel, teclado e acessibilidade.
- Validar acesso público ou autorizado pelos jurados.

A aprovação de reconciliação não equivale à homologação completa da aplicação.
