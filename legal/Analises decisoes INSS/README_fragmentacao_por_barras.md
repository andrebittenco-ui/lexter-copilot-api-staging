# Fragmentação por Barras Duplas (//) - Documento Parte 2

## Resumo do Processo

O documento `acordaos formatados parte 2.md` foi fragmentado em **274 fragmentos** separados, cada um contendo o conteúdo entre barras duplas (`//`).

### Estrutura Identificada

O documento original continha múltiplos blocos de texto separados pelo padrão `//`. Cada fragmento incluía:
- Cabeçalho com informações do processo
- Relatório
- Voto do relator
- Ementa
- Assinatura do magistrado

### Script Utilizado

Foi criado o script `fragmentar_por_barras.py` que:

1. **Identifica os separadores**: Usa regex para encontrar `//` (barras duplas)
2. **Extrai informações do processo**: Captura o número do processo para nomear os arquivos
3. **Cria arquivos individuais**: Cada fragmento é salvo em um arquivo separado
4. **Nomeia os arquivos**: Usa o número do processo quando disponível, ou índice numérico

### Resultado

- **274 fragmentos** foram extraídos e salvos na pasta `fragmentos_por_barras/`
- Cada arquivo contém um fragmento completo sem as barras duplas
- Os nomes dos arquivos seguem o padrão: `fragmento_[numero_processo].md`

### Arquivos Gerados

Exemplos de arquivos criados:
- `fragmento_5101805_22_2024_4_03.md`
- `fragmento_5000847_05_2023_4_03.md`
- `fragmento_5000110_88_2025_4_03.md`
- `fragmento_001.md` (quando não há número de processo)
- etc.

### Benefícios da Fragmentação

1. **Separação precisa**: Cada fragmento representa um bloco de texto completo entre barras
2. **Facilita análise**: Cada fragmento pode ser analisado individualmente
3. **Melhora organização**: Estrutura mais clara e navegável
4. **Permite busca específica**: Possibilidade de buscar por número de processo
5. **Facilita processamento**: Arquivos menores são mais fáceis de processar

### Como Usar

Para fragmentar outros documentos similares:

```bash
python3 fragmentar_por_barras.py
```

O script irá:
- Ler o arquivo `acordaos formatados parte 2.md`
- Criar a pasta `fragmentos_por_barras/` se não existir
- Gerar um arquivo separado para cada fragmento encontrado entre barras duplas

### Diferença da Fragmentação Anterior

- **Fragmentação anterior**: Separava por `### Acórdão` (45 acórdãos)
- **Fragmentação atual**: Separa por `//` (274 fragmentos)
- **Resultado**: Fragmentação mais granular e precisa

### Estrutura dos Fragmentos

Cada fragmento contém:
1. **Cabeçalho**: Informações do processo e partes
2. **Relatório**: Descrição do caso
3. **Voto**: Análise e fundamentação do relator
4. **Ementa**: Resumo da decisão
5. **Assinatura**: Nome do magistrado

### Observações

- Alguns fragmentos podem ser pequenos (menos de 10 caracteres) e foram filtrados
- Fragmentos sem número de processo recebem nomeação numérica sequencial
- O conteúdo é preservado exatamente como estava no documento original 