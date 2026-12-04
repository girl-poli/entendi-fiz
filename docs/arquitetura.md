# Arquitetura técnica

```mermaid
flowchart TD
    U[Landing e quatro jornadas PT/EN] --> F[HTML, CSS e JavaScript]
    F --> A[FastAPI]
    A --> D[SQLite: dados fictícios]
    A --> S[Proteção de requisições Lina]
    S --> L[Contextos e personalidades]
    L --> D
    L --> C[Controle estimado de custos]
    C --> O[OpenAI Responses API]
```

O frontend apresenta indicadores, gráficos, detalhes de cotas e fontes. O backend fornece consultas parametrizadas e leitura do SQLite. A IA educativa não recebe acesso ao banco. A IA do investidor original usa ferramentas financeiras autorizadas; investidores complementares e jornadas profissionais recebem contextos estruturados. A apresentação em inglês não converte moedas.

| Rota | Função |
|---|---|
| `/`, `/gestao` | Interfaces |
| `/api/status` | Estado e versão interna |
| `/api/dados-extrato-completo/{investidor}` | Extrato individual demonstrativo |
| `/api/perfis/catalogo` | Catálogo |
| `/api/perfis/{perfil}/{codigo}` | Contexto por perfil |
| `/api/lina` | Investidor |
| `/api/lina/profissional` | Assessor, gestor e gerente |
| `/api/lina/educativa` | Educação financeira |

O banco preserva as tabelas originais e usa tabelas complementares para Daniel e Eduardo. As migrações não devem ser executadas sobre a base final sem necessidade e backup. Não há autenticação real, isolamento de sessão de produção ou promessa de disponibilidade pública. O modelo e as credenciais são configurados no servidor; nunca incluir o `.env` no Git.
