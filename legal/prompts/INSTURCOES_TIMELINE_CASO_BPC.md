# 📋 Instruções para Elaboração de Timeline de Caso BPC LOAS

## 🎯 Objetivo
Este documento estabelece as diretrizes e boas práticas para a criação de timelines (linhas do tempo) detalhadas de casos de BPC LOAS, permitindo um acompanhamento cronológico claro e eficiente do processo **com verificação de confiabilidade através de quotes literais**.

## 📑 Estrutura do Timeline

### 1. **Informações Gerais do Caso**
- **Nome do Requerente**
- **Claim ID e Partner ID**
- **Estágio Atual do Processo**
- **Data de Extração dos Dados**
- **Responsável pelo Caso**

### 2. **Tabela Principal do Timeline**
Utilize **SEMPRE** o formato markdown com a nova coluna de quotes literais:

```markdown
| Data | Evento | Tipo | Informação Crucial | Status/Resultado | Quote Literal/Observações |
|------|--------|------|-------------------|------------------|---------------------------|
| DD/MM/AAAA | Descrição do evento | Categoria | Informação relevante | Status atual | *"Quote literal"* - Contexto adicional |
```

### 3. **🔍 METODOLOGIA DE VERIFICAÇÃO COM QUOTES LITERAIS**

#### **Princípio Fundamental**
> **TODA informação inserida no timeline DEVE ser fundamentada por uma quote literal extraída do arquivo fonte (dump da conversa)**

#### **Formato Obrigatório para Quotes**
- Use **itálico** para quotes: `*"texto literal extraído"*`
- Inclua context após a quote: `*"quote literal"* - Contexto explicativo`
- Para números/datas específicos use **negrito**: `**27 dias**: *"10/10/2019 - 06/11/2019"*`

#### **Exemplos de Quotes Corretas**
✅ `*"não consigo, tipo assim, eu consigo até emprego, mas depois de alguns dias eu tenho uma recaída"*`
✅ `**79 dias**: *"13/08/2024 - 31/10/2024"* - Maior período recente`
✅ `*"o paciente estará total e temporariamente incapacitado para sua atividade laboral habitual"* - Dr. Thales (CRM 197888)`

#### **O que NÃO fazer**
❌ Informações sem quote de suporte
❌ Interpretações pessoais sem fundamentação
❌ Datas ou fatos não confirmados no arquivo fonte

### 4. **Categorias de Eventos**
Classifique cada evento nas seguintes categorias:

#### 🏥 **Médico/Saúde**
- Consultas médicas
- Internações
- Laudos médicos
- Receitas e medicamentos
- Exames e diagnósticos

#### 🏢 **Administrativo**
- Contato inicial com o escritório
- Envio de documentos
- Atualizações de cadastro
- Comunicações oficiais

#### ⚖️ **Jurídico**
- Processos judiciais anteriores
- Decisões do INSS
- Recursos interpostos
- Perícias agendadas

#### 💼 **Trabalhista**
- Vínculos empregatícios
- Demissões/rescisões
- Tentativas de recolocação

#### 🏠 **Social/Familiar**
- Mudanças de endereço
- Alterações na composição familiar
- Questões do CadÚnico

## 🔍 **PROCESSO DE VERIFICAÇÃO DE CONFIABILIDADE**

### **Etapa 1: Extração de Quotes**
1. Leia **todo** o arquivo dump da conversa
2. Identifique informações-chave para o timeline
3. Extraia **literalmente** as falas/documentos que comprovam cada fato
4. Anote discrepâncias ou conflitos entre fontes

### **Etapa 2: Validação Cruzada**
- Compare informações de diferentes momentos da conversa
- Identifique padrões consistentes
- Sinalize divergências para esclarecimento
- Priorize informações mais específicas e detalhadas

### **Etapa 3: Documentação de Fontes**
- Sempre cite a fonte da informação
- Use referencias como: "Carteira de Trabalho Digital", "Laudo médico", "Fala do cliente"
- Inclua CRMs, números de processos, datas específicas

### **Exemplo de Verificação Completa**
```markdown
| **19/05/2022** | Laudo médico incapacidade | 🏥 Médico | "Total e temporariamente incapacitado" | ✅ Emitido | *"o paciente estará total e temporariamente incapacitado para sua atividade laboral habitual"* - Dr. Thales B.M. Felício (CRM 197888) |
```

## 🔧 **Boas Práticas Atualizadas**

### **1. Cronologia Rigorosa com Fontes**
- Ordene SEMPRE os eventos por data (mais antigo → mais recente)
- Use formato DD/MM/AAAA para datas completas
- **OBRIGATÓRIO**: Cada data deve ter quote comprobatória
- Para períodos aproximados, use "Aproximadamente MM/AAAA" E cite a fonte da estimativa

### **2. Informações Cruciais Fundamentadas**
Para cada evento, identifique e destaque **COM QUOTES**:
- **CIDs e diagnósticos médicos** - quote do laudo/prontuário
- **Datas de internação e alta** - quote de documentos oficiais
- **Valores de renda e composição familiar** - quote de carteira de trabalho ou declarações
- **Status de documentação** - quote de listas de documentos
- **Decisões administrativas importantes** - quote de comunicações oficiais

### **3. Códigos de Status**
Utilize emojis para facilitar a visualização:
- ✅ **Concluído/Aprovado**
- 🔄 **Em andamento**
- ⏳ **Aguardando**
- ❌ **Negado/Rejeitado**
- ⚠️ **Atenção necessária**
- 📋 **Documentação pendente**

### **4. Seção de Pontos Críticos com Evidências Literais**
Sempre inclua uma seção dedicada com quotes que fundamentem:

```markdown
## 🚨 **PONTOS CRÍTICOS IDENTIFICADOS**

### ⚠️ **Padrão de Incapacidade Laboral DOCUMENTADO**
> **EVIDÊNCIA LITERAL**: *"quote que comprova incapacidade"*
>
> **DADOS CONCRETOS**:
> - Período 1: X dias (*"quote data específica"*)
> - Período 2: Y dias (*"quote data específica"*)
>
> **CONCLUSÃO**: Análise baseada nos dados literais
```

### **5. Análise de Divergências**
Quando encontrar informações conflitantes:

```markdown
⚠️ **DIVERGÊNCIA IDENTIFICADA**:
- **Fonte A**: *"quote da primeira fonte"*
- **Fonte B**: *"quote da segunda fonte"*
- **RECOMENDAÇÃO**: Usar informação mais específica/recente
```

## 🎨 **Formatação Visual Atualizada**

### **Seções Obrigatórias do Timeline**
```markdown
## 📅 **TIMELINE CRONOLÓGICO COMPLETO**
[Tabela principal com quotes]

## 🚨 **PONTOS CRÍTICOS IDENTIFICADOS**
[Análise fundamentada em quotes]

## ⏳ **PENDÊNCIAS ATUAIS**
[Status atual com quotes quando disponível]

## 📈 **ANÁLISE TRABALHISTA FUNDAMENTADA**
[Histórico trabalhista com quotes comprobatórias]

## 🎯 **PRÓXIMOS PASSOS ESTRATÉGICOS**
[Ações baseadas na análise das evidências]
```

### **Rodapé Obrigatório**
Sempre inclua ao final:

```markdown
**📚 Fontes**: Todas as informações são baseadas em quotes literais extraídas do dump da conversa (arquivo `nome_do_arquivo.txt`)
```

## ✅ **Checklist de Qualidade Atualizado**

Antes de finalizar o timeline, verifique:

### **Verificação de Confiabilidade**
- [ ] **95%+ das informações possuem quotes literais de suporte**
- [ ] Divergências identificadas e documentadas
- [ ] Fontes específicas citadas (CRM, números de processo, etc.)
- [ ] Padrões confirmados por múltiplas evidências

### **Estrutura e Formato**
- [ ] Todos os eventos estão em ordem cronológica
- [ ] Datas estão no formato correto e consistente
- [ ] Categorias estão claramente identificadas
- [ ] Status/resultados estão atualizados
- [ ] Formatação markdown está correta

### **Conteúdo**
- [ ] Timeline permite entendimento rápido do caso
- [ ] Pontos críticos bem fundamentados
- [ ] Próximos passos claramente definidos
- [ ] Grau de confiabilidade avaliado

## 📊 **Níveis de Confiabilidade**

Classifique seu timeline:

- **🟢 ALTA CONFIABILIDADE (90-100%)**: Todas as informações principais possuem quotes literais
- **🟡 MÉDIA CONFIABILIDADE (70-89%)**: Maioria das informações fundamentadas, algumas lacunas
- **🔴 BAIXA CONFIABILIDADE (<70%)**: Muitas informações sem fundamentação - REFAZER

## 📝 **Exemplo Completo de Entrada Verificada**

```markdown
| Data | Evento | Tipo | Informação Crucial | Status/Resultado | Quote Literal/Observações |
|------|--------|------|-------------------|------------------|---------------------------|
| **13/12/2001** | Início tratamento CAPS | 🏥 Médico | CID F19.2 - Dependência múltiplas drogas | ✅ Iniciado | *"Em acompanhamento em caráter Ambulatorial desde 13/12/2001"* - Primeiro registro oficial |
| **10/10/2019** | Consultor de Negócios | 💼 Trabalhista | LUANDRE TEMPORÁRIOS - R$ 1.264,00 | ❌ Rescindido | **27 dias**: *"10/10/2019 - 06/11/2019"* - Incapacidade de manter emprego |
```

---

## 🔬 **METODOLOGIA DE VALIDAÇÃO FINAL**

### **Antes de Entregar o Timeline**
1. **Releia o arquivo fonte completo** para verificar se perdeu alguma informação importante
2. **Conte as informações com quotes vs. sem quotes** - meta: 95%+ com quotes
3. **Verifique se há padrões não identificados** que fortaleçam o caso
4. **Confirme se todas as datas estão corretas** comparando com múltiplas fontes quando disponível
5. **Certifique-se que o timeline "conta uma história"** clara e convincente

### **Indicadores de Qualidade**
- ✅ **Timeline Excelente**: Leitura fluida, fundamentação sólida, argumentação convincente
- ⚠️ **Timeline Bom**: Informações corretas, algumas lacunas de fundamentação
- ❌ **Timeline Insuficiente**: Muitas informações não fundamentadas, dificulta argumentação

---

📋 **Lembre-se**: Um timeline bem elaborado **E FUNDAMENTADO** é crucial para o sucesso do caso. As quotes literais garantem credibilidade e facilitam a argumentação jurídica junto ao INSS.
