# Documentação de Features

## Sumário

Este diretório contém a documentação técnica de todas as features do sistema Lexter Copilot. Cada feature é documentada em sua própria pasta com convenções específicas de nomenclatura e estrutura. A documentação visa facilitar o entendimento, implementação e manutenção das funcionalidades.

## Estrutura de Organização

### Convenção de Nomes de Pastas
- **Formato**: `YYYYMMDD_NOME_DESCRITIVO`
- **Exemplo**: `20250703_KNOWLEDGE_BLOCKS_CONFIGS`
- **Padrão**: Use data de início + nome em maiúsculas separado por underscores

### Estrutura de Arquivos por Feature
```
docs/features/
├── YYYYMMDD_NOME_FEATURE/
│   ├── 0_REQUISITOS.md          # Requisitos e especificações
```

### Tipos de Documentação
- **Requisitos**: Objetivos, contexto, esquemas de dados, regras de negócio
- **Ideia Inicial**: Brainstorming e conceitos preliminares
- **Implementação**: Detalhes técnicos, APIs, integrações
- **Planejamento**: Roadmaps e fases de desenvolvimento

## Diretrizes de Documentação

### DOs ✅
1. **Seja específico**: Use objetivos claros e mensuráveis
2. **Inclua contexto**: Explique o "por quê" além do "como"
3. **Documente esquemas**: Sempre inclua estruturas de dados (DynamoDB, APIs, etc.)
4. **Use exemplos**: Forneça casos de uso práticos e código quando possível
5. **Mantenha atualizado**: Revise a documentação junto com mudanças no código
6. **Estruture logicamente**: Use seções numeradas e hierarquia clara
7. **Inclua diagramas**: Use Mermaid para visualizações quando apropriado

### DON'Ts ❌
1. **Evite jargões excessivos**: Mantenha a linguagem acessível
2. **Não duplique informações**: Referencie outras documentações quando necessário
3. **Não documente apenas código**: Inclua sempre o contexto de negócio
4. **Não ignore edge cases**: Documente comportamentos especiais e limitações
5. **Não esqueça dos DON'Ts**: Sempre inclua o que NÃO deve ser feito

### Template Base para Requisitos
```markdown
# Nome da Feature

## Objetivo
Descrição clara do que a feature resolve

## Contexto
Background e motivação para a feature

## Esquema/Estrutura
Tabelas, APIs, modelos de dados

## Requisitos Funcionais
Lista numerada de funcionalidades

## Casos de Uso
Exemplos práticos com dados

## DOs e DON'Ts
Diretrizes de implementação

## Roadmap/Próximos Passos
Fases de desenvolvimento
```

Esta estrutura garante consistência e facilita a colaboração entre equipes de desenvolvimento, produto e QA.
