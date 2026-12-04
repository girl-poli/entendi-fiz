# Metodologia financeira

Período: dezembro/2025 a novembro/2026. Unidade de patrimônio e resultado: BRL; preço unitário da cota: USD; câmbio: BRL por USD. Movimentações consideradas no fechamento do mês.

Para Q cotas iniciais, preços P0 e P1 em USD e câmbio X0 e X1 em BRL/USD:

- Saldo inicial = Q × P0 × X0.
- Efeito do investimento = Q × (P1 − P0) × X0.
- Efeito do dólar = Q × P1 × (X1 − X0).
- Resultado líquido = efeito do investimento + efeito do dólar − taxas.
- Saldo final = saldo inicial + entradas − retiradas + resultado líquido.

A ordem da decomposição atribui o termo de interação ao câmbio. Não há dupla contagem. A movimentação de fechamento altera a posição para o período seguinte. O resultado exibido em centavos é reconciliado pelo saldo final menos saldo inicial menos entradas mais retiradas; o ajuste de arredondamento é explicitado quando necessário.

## Percentuais

- Valorização da cota = (P1/P0 − 1) × 100.
- Variação cambial = (X1/X0 − 1) × 100.
- Rentabilidade mensal = resultado líquido / saldo inicial × 100, sob a convenção de fluxo no fechamento.
- Rentabilidade composta de meses = (produto de (1 + retorno mensal em decimal) − 1) × 100, quando todos os períodos são válidos.
- Crescimento do saldo = (saldo final / saldo inicial − 1) × 100; não é rentabilidade.

Quando o denominador é zero ou dados essenciais faltam, não se deve inventar percentual. Indicadores acumulados e agregados precisam ser conferidos individualmente na interface; não confundir rendimento acumulado em reais com retorno composto.

## Exemplo independente

100 cotas, USD 10 → USD 10,50, câmbio 5,00 → 4,80, sem taxas ou fluxos: saldo inicial R$ 5.000, efeito da cota +R$ 250, efeito cambial −R$ 210, saldo final R$ 5.040 e resultado +R$ 40 (0,80%). A cota subiu 5% em USD, o dólar caiu 4% em BRL.

## Rastreabilidade

Posições, cotações e movimentações são identificadas por registros de origem. As telas de detalhamento permitem verificar valores e fórmulas. Fontes retornadas pela IA não substituem a conferência do registro e do período.
