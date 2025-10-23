# Pensão por Óbito (Pensão por Morte) - Resumo Estruturado

## 1. Critérios de Qualificação e Desqualificação

### 1.1 Requisitos Essenciais
- **Falecimento de segurado**: Confirmar se o falecido era segurado do INSS (contribuinte ativo, em período de graça) ou aposentado na data do óbito
- **Qualificação como dependente**: Verificar se o requerente se enquadra nas categorias de dependentes elegíveis
- **Prova de dependência e relação**: Comprovar vínculo conforme categoria do dependente

### 1.2 Categorias de Dependentes
- **1ª Classe**: Cônjuge, companheiro(a), filhos menores de 21 anos ou inválidos
- **2ª Classe**: Pais (se não houver dependentes de 1ª classe)
- **3ª Classe**: Irmãos menores de 21 anos ou inválidos (se não houver dependentes anteriores)

### 1.3 Situações de Desqualificação
- Falecido não era segurado do INSS na data do óbito
- Requerente não é dependente habilitado do segurado falecido
- Não há comprovação de vínculo ou dependência exigida
- Acúmulo não permitido de benefícios

## 2. Roteiro de Triagem

### 2.1 Bloco 1: Identificação do Falecido e Dependente
**Questões-chave:**
- Nome completo e data do falecimento
- Relação de parentesco com o falecido
- Situação contributiva do falecido (aposentado/trabalhando)
- Identificação de outros dependentes potenciais

### 2.2 Bloco 2: Comprovação de Vínculo
**Para Cônjuges:**
- Casamento formal: data e duração
- Documentação: certidão de casamento

**Para Companheiros (União Estável):**
- Formalização da união
- Tempo de convivência
- Documentos probatórios disponíveis

**Para Filhos:**
- Idade atual
- Status de estudante
- Eventual incapacidade

### 2.3 Bloco 3: Histórico e Documentação
- Tentativas anteriores de pedido
- Outros benefícios do falecido
- Documentação já disponível
- Situações especiais ou peculiaridades

## 3. Documentação Necessária

### 3.1 Documentos do Falecido (Segurado)
- **Certidão de Óbito** (original)
- **Documento de Identidade e CPF**
- **Documentos sobre condição de segurado:**
  - Carteira de Trabalho
  - Carnês/Guias de contribuição
  - Número do benefício (se aposentado)

### 3.2 Documentos do Dependente Requerente
- **Documento de Identidade e CPF**
- **Prova do vínculo:**
  - Cônjuge: Certidão de Casamento atualizada
  - União estável: Documentos comprobatórios da união
  - Filhos: Certidão de Nascimento
  - Pais: Certidão de Nascimento do falecido
  - Irmãos: Certidões de nascimento + prova de dependência

### 3.3 Documentos Complementares
- **Extrato do CNIS do falecido**
- **Carta de Concessão da aposentadoria** (se aplicável)
- **Documentos de união estável** (múltiplos)
- **Decisões judiciais prévias** (se houver)
- **Carta de Indeferimento do INSS** (tentativas anteriores)

## 4. Orientações para Atendimento

### 4.1 Aspectos Comportamentais
- Demonstrar sensibilidade à situação de luto
- Expressar condolências no início do atendimento
- Manter tom calmo e respeitoso
- Oferecer tempo se a pessoa se emocionar
- Ser delicado ao abordar questões de comprovação

### 4.2 Organização da Documentação
- Separar documentos por categoria
- Explicar a necessidade de cada documento
- Dar exemplos concretos de documentos aceitos
- Oferecer ajuda prática para obtenção de documentos
- Propor soluções para documentos em falta

## 5. Considerações Especiais

### 5.1 Prazos e Retroatividade
- Pedido em até 90 dias: pensão retroage à data do óbito
- Pedido após 90 dias: retroage apenas à data do pedido

### 5.2 Duração do Benefício
- Casamento com menos de 2 anos: pensão temporária de 4 meses (exceto em caso de acidente)
- Demais casos: conforme regras gerais de duração

### 5.3 Divisão entre Dependentes
- Pensão é dividida igualmente entre todos os dependentes habilitados da mesma classe
- Importante identificar todos os dependentes potenciais

## 6. Resultado da Análise

### 6.1 Formato de Retorno
```json
{
  "approved": boolean,
  "issues": ["lista de questões impeditivas"]
}
```

### 6.2 Critério de Aprovação
- **Aprovado**: Quando segurado falecido e dependente qualificado atendem aos requisitos
- **Reprovado**: Quando há impedimentos listados em "issues"

## 7. Fluxo de Trabalho Sugerido

1. **Triagem inicial**: Identificar dependente e falecido
2. **Verificação de requisitos**: Aplicar critérios de qualificação
3. **Coleta de documentos**: Solicitar documentação necessária
4. **Análise final**: Determinar viabilidade do pedido
5. **Protocolo**: Dar entrada no pedido junto ao INSS
6. **Acompanhamento**: Monitorar andamento do processo
