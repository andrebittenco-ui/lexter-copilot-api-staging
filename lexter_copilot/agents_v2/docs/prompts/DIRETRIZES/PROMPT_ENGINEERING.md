# Diretrizes de Prompt Engineering

## Princípios Gerais

### Clareza e Especificidade
- **Quando usar**: Em qualquer prompt onde precisão é crítica
- **Como aplicar**:
  - Seja específico sobre o formato esperado da saída
  - Defina claramente o escopo e limitações
  - Use exemplos concretos quando possível
- **Quando evitar**: Em casos onde se deseja respostas mais criativas ou exploratórias

### Contextualização
- **Quando usar**: Ao trabalhar com domínios específicos ou tarefas técnicas
- **Como aplicar**:
  - Forneça informações relevantes sobre o domínio
  - Explique termos técnicos importantes
  - Estabeleça o cenário/situação
- **Quando evitar**: Em tarefas simples onde contexto adicional pode confundir

### Estruturação em Etapas
- **Quando usar**: Para tarefas complexas ou que exigem múltiplos passos
- **Como aplicar**:
  - Divida a tarefa em subtarefas claras
  - Numere os passos sequencialmente
  - Estabeleça dependências entre etapas
- **Quando evitar**: Em tarefas simples onde estruturação adicional é desnecessária

## Técnicas Específicas

### Role Prompting
- **Quando usar**: Para obter respostas especializadas
- **Como aplicar**:
  - Defina claramente o papel/expertise esperado
  - Especifique o nível de conhecimento
  - Estabeleça o público-alvo
- **Quando evitar**: Em tarefas que não requerem expertise específica

### Chain-of-Thought
- **Quando usar**: Para raciocínio complexo ou resolução de problemas
- **Como aplicar**:
  - Peça explicações passo-a-passo
  - Solicite justificativas para decisões
  - Use marcadores para organizar o pensamento
- **Quando evitar**: Em tarefas diretas onde o processo não é importante

### Few-Shot Learning
- **Quando usar**: Para estabelecer padrões específicos de resposta
- **Como aplicar**:
  - Forneça 2-3 exemplos claros
  - Mantenha consistência no formato
  - Use exemplos representativos
- **Quando evitar**: Quando exemplos podem limitar a criatividade necessária

## Práticas de Refinamento

### Iteração e Feedback
- **Quando usar**: Para melhorar progressivamente a qualidade das respostas
- **Como aplicar**:
  - Analise as respostas iniciais
  - Ajuste o prompt baseado em falhas
  - Documente melhorias
- **Quando evitar**: Em situações que exigem resposta imediata perfeita

### Validação de Saída
- **Quando usar**: Em casos que exigem alta precisão ou conformidade
- **Como aplicar**:
  - Defina critérios de sucesso claros
  - Inclua checklist de validação
  - Especifique formato esperado
- **Quando evitar**: Em tarefas exploratórias ou criativas

### Controle de Temperatura
- **Quando usar**: Para ajustar criatividade vs precisão
- **Como aplicar**:
  - Baixa (0.1-0.3): Para tarefas técnicas/factuais
  - Média (0.4-0.7): Para equilíbrio
  - Alta (0.8-1.0): Para criatividade
- **Quando evitar**: Quando o modelo não suporta este parâmetro

## Considerações de Segurança

### Sanitização de Entrada
- **Quando usar**: Sempre que houver input do usuário
- **Como aplicar**:
  - Valide entradas antes do processamento
  - Remova conteúdo potencialmente prejudicial
  - Use escape em caracteres especiais
- **Quando evitar**: Nunca evite - sempre importante

### Limitação de Escopo
- **Quando usar**: Para prevenir desvios ou mal uso
- **Como aplicar**:
  - Defina claramente os limites da tarefa
  - Especifique o que não deve ser feito
  - Implemente verificações de segurança
- **Quando evitar**: Em ambientes totalmente controlados

## Manutenção e Documentação

### Versionamento de Prompts
- **Quando usar**: Em projetos de longa duração ou equipe
- **Como aplicar**:
  - Mantenha histórico de versões
  - Documente mudanças e razões
  - Use sistema de controle de versão
- **Quando evitar**: Em projetos pequenos ou únicos

### Documentação de Resultados
- **Quando usar**: Para melhoria contínua e auditoria
- **Como aplicar**:
  - Registre sucessos e falhas
  - Documente padrões observados
  - Mantenha métricas de performance
- **Quando evitar**: Em testes rápidos ou protótipos
