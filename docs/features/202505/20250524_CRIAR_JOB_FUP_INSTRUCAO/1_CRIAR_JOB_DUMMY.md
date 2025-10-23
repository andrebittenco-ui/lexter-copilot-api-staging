# Criar Job

## Objetivo

Crie um job para o nome `fup_administrative_case_proceedings`, ainda com codigo dummy

## Instruções

- Leia todos os arquivos relacionados abaixo
- Crie todos os arquivos para o novo job, a principio sem nenhuma logica implementada. A logica ficara para etapa subsequente
- O job deve ser criado já com a feature flag `FUP_ADMINISTRATIVE_CASE_PROCEEDINGS` implementada
- **Frequência**: 15 minutos (conforme boas práticas para evitar sobrecarga)
- **Horário**: 7h às 23h horário de Brasília (seguindo horário comercial distribuído)

## Boas Práticas a Implementar

- Execução distribuída ao longo do horário comercial para evitar acúmulo
- Indexação otimizada para filtros recorrentes
- Configuração de cron job para 15 minutos de intervalo

## Arquivos relacionados:

- `docs/features/20250524_CRIAR_JOB_FUP_INSTRUCAO/0_REQUISITOS.md`
- `docs/BOAS_PRATICAS_JOBS.md`
- `lexter_copilot/core/config.py`
- `lexter_copilot/external_services/feature_flags.py`
- `lexter_copilot/jobs/fup_administrative_case_proceedings/lambda_handler.py`
- Exemplo de job existente:
```
lexter_copilot/jobs/
├── __init__.py
├── abandon_classification
│   ├── Dockerfile.abandon-classification
│   ├── __init__.py
│   └── lambda_handler.py
```
```
lexter_copilot/config_files/
├── base.yml
├── production.yml
├── sandbox.yml
└── staging.yml
```
