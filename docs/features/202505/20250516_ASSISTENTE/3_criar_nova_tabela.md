# Criar tabela nova para

## Objetivo
- Apenas criar a tabela, que sera utilzada posteriormente para esse novo serviço
- Atualizar os testes de infra para incorporar a tabela na stack certa

## Instruções
- Criar a tabela na stack `cdk/stacks/db_stack.py`
    - Dar um nome diferente para nao confundir com a 'table' da main que esta em 'cfg.table'
    - Nao esqueca, nomes de variaveis, classes etc. devem estar em ingles. Apenas comentarios podem ficar em portugues
- Adicionar a tabela nas demais stacks
- Adicionar no cfg
- Ajustar os config files
- Na parte do cdk e dar permissoes, faca uma implementacao igual a do qa_table. Ou seja, se o campo for opcional, faca tambem opcional, se for direto, passe direto, sempre logo apos o qa_table
- Sempre que adicionar um atributo nao opcional em alguma funcao, ou alterar o nome de um atributo, revise todas as instancias onde a funcao eh utilizada e ajuste caso necessário

## Arquivos relacionados:
- `lexter_copilot/core/database.py`
- `lexter_copilot/core/config.py`
- `lexter_copilot/config_files/sandbox.yml`
- `lexter_copilot/config_files/staging.yml`
- `lexter_copilot/config_files/production.yml`
- `lexter_copilot/constants.py`
- `cdk/stacks/main_stack.py`
- `cdk/stacks/shared.py`
- Testes:
    - `tests/infrastructure/test_cdk_nag.py`
    - `tests/infrastructure/test_cdk.py`
