# Guideline de como criar um novo benefício

1. Criar a implementação dummy do benefício (1_CRIAR_IMPLEMENTACAO_DUMMY.md)
- Adicionar item do beneficio no arquivo em `lexter_copilot/services/benefits/assets/benefit/<<benefit_category>>.yml`
- Criar arquivo do beneficio tipo `lexter_copilot/services/benefits/assets/benefit_stages/<<benefit_name>>.yml`
- Exemplo de referencia: `lexter_copilot/services/benefits/assets/benefit_stages/bpc_pcd_triagem.yml`
- Arquivos relevantes:
    - `lexter_copilot/services/benefits/schemas.py`
    - `lexter_copilot/services/benefits/enums.py`
- Instrução: Ler os arquivos mencionados antes, e depois faca uma versao bem simples, apenas com no maximo uma frase para cada campo. A ideia eh apenas criar o esqueleto

2. Criar arquivo base do beneficio
