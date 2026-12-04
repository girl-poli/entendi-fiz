# Governança e uso responsável da Lina

| Contexto | Dados previstos |
|---|---|
| Educativa | Conhecimento geral; sem dados de investidores |
| Investidor | Extrato selecionado e períodos disponíveis |
| Assessor | Clientes vinculados e metas demonstrativas |
| Gestor | Fundos agregados, sem identificação individual |
| Gerente | Equipe vinculada, indicadores e metas |

O servidor define o perfil e o contexto. Perguntas e histórico do navegador são conteúdo não confiável. Os prompts orientam a não inventar valores, não prometer retorno, não recomendar produtos específicos, não revelar credenciais e não extrapolar o escopo. O histórico é limitado a seis mensagens. A IA deve indicar limitações quando os dados não sustentam uma resposta.

O middleware aplica limites demonstrativos de requisições e simultaneidade; o controle financeiro registra tokens e estimativa de custo em CSV, com orçamento configurado de USD 5 e limite preventivo de USD 4. Valores são estimativas locais, não comprovante de faturamento; as tarifas e disponibilidade do modelo precisam ser verificadas antes de uso externo. O controle local não é garantia distribuída de orçamento. A configuração de respostas usa `store=False` nas chamadas ao provedor.

A seleção de perfis não constitui autenticação. Para produção, implementar identidade, autorização por usuário, auditoria, proteção de segredos, gestão de consentimento e monitoramento. A eficácia dos guardrails depende de testes adversariais e revisão semântica; não declarar proteção absoluta.
