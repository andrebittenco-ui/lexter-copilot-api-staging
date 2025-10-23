# Fragmentação de Acórdãos - Documento Parte 2

## Resumo do Processo

O documento `acordaos formatados parte 2.md` foi fragmentado em 45 arquivos separados, cada um contendo um acórdão individual.

### Estrutura Identificada

O documento original continha múltiplos acórdãos separados pelo padrão `### Acórdão`. Cada acórdão incluía:
- Cabeçalho com informações do processo
- Relatório
- Voto do relator
- Ementa

### Script Utilizado

Foi criado o script `fragmentar_acordaos.py` que:

1. **Identifica os separadores**: Usa regex para encontrar `### Acórdão`
2. **Extrai informações do processo**: Captura o número do processo para nomear os arquivos
3. **Cria arquivos individuais**: Cada acórdão é salvo em um arquivo separado
4. **Nomeia os arquivos**: Usa o número do processo quando disponível, ou índice numérico

### Resultado

- **45 acórdãos** foram extraídos e salvos na pasta `acordaos_fragmentados/`
- Cada arquivo contém um acórdão completo com o prefixo `### Acórdão`
- Os nomes dos arquivos seguem o padrão: `acordao_[numero_processo].md`

### Arquivos Gerados

Exemplos de arquivos criados:
- `acordao_5000847_05_2023_4_03.md`
- `acordao_5000110_88_2025_4_03.md`
- `acordao_5003015_03_2024_4_03.md`
- etc.

### Benefícios da Fragmentação

1. **Facilita a análise**: Cada acórdão pode ser analisado individualmente
2. **Melhora a organização**: Estrutura mais clara e navegável
3. **Permite busca específica**: Possibilidade de buscar por número de processo
4. **Facilita processamento**: Arquivos menores são mais fáceis de processar

### Como Usar

Para fragmentar outros documentos similares:

```bash
python3 fragmentar_acordaos.py
```

O script irá:
- Ler o arquivo `acordaos formatados parte 2.md`
- Criar a pasta `acordaos_fragmentados/` se não existir
- Gerar um arquivo separado para cada acórdão encontrado 