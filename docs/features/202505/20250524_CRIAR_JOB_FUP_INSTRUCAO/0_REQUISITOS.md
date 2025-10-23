# Job de follow-up para conversas em instrução com IA ativa

## Objetivo:
Criar job automático para gerenciar conversas na etapa "Em instrução do caso administrativo" quando a IA está ativa.

## Job Proposto:

### Job: Follow-up IA Ativa
**Frequência:** A cada 15 min (conforme boas práticas para evitar sobrecarga)
**Critérios:**
- Etapa: "Em instrução do caso administrativo"
- IA: Ativa
- Última mensagem: da Lexter (assistente)
- Tempo desde última mensagem: > 12 horas
- Horário: comercial (seg-sex, 7h-23h horário de Brasília)
**Ação:** Reativar conversa com IA para novo follow-up

Obs.: Indexar a base com os campos mais acessados nesses jobs recorrentes (conforme boas práticas)

## Configurações Gerais:

### Horário Comercial:
- Segunda a Sexta: 7h às 23h (horário de Brasília - UTC-3)
- Execução distribuída ao longo do horário comercial para evitar acúmulo
- Implementação de lógica para reduzir chance de banimento por concentração de envios

### Boas Práticas Aplicadas:
- Frequência de 15 minutos para distribuir carga
- Execução espalhada durante horário comercial
- Indexação otimizada para filtros recorrentes
