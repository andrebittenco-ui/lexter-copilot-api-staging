# Exemplo de Uso - Fragmentação de Novos Arquivos

## 🎯 Cenário
Você tem um novo arquivo de decisões judiciais e quer fragmentá-lo e adicionar à pasta consolidada.

## 📁 Estrutura Atual
```
legal/Analises decisoes INSS/
├── decisoes_consolidadas/     # 76 decisões (decisao_001.md até decisao_076.md)
├── fragmentar_e_adicionar.py  # Script para adicionar novos arquivos
├── novo_arquivo.md            # Seu novo arquivo
└── ...
```

## 🚀 Passo a Passo

### 1. Verificar decisões existentes
```bash
cd "legal/Analises decisoes INSS"
python3 fragmentar_e_adicionar.py --list
```

**Resultado:**
```
📋 Decisões consolidadas (76 arquivos):
  - decisao_001.md
  - decisao_002.md
  ...
  - decisao_076.md
```

### 2. Fragmentar e adicionar novo arquivo
```bash
python3 fragmentar_e_adicionar.py "novo_arquivo.md"
```

**Resultado esperado:**
```
🔍 Analisando arquivo: novo_arquivo.md
📊 Próximo número disponível: 77
⚙️  Fragmentando arquivo...
📁 Encontrados 15 arquivos fragmentados
✅ Adicionado: decisao_077.md
✅ Adicionado: decisao_078.md
...
✅ Adicionado: decisao_091.md

🎉 Concluído!
📊 Arquivos adicionados: 15
📁 Total na pasta consolidada: 91
```

### 3. Verificar resultado final
```bash
python3 fragmentar_e_adicionar.py --list
```

**Resultado:**
```
📋 Decisões consolidadas (91 arquivos):
  - decisao_001.md
  - decisao_002.md
  ...
  - decisao_076.md
  - decisao_077.md  # Novos arquivos
  - decisao_078.md
  ...
  - decisao_091.md
```

## 🔧 Funcionalidades do Script

### ✅ Detecção Automática
- Identifica automaticamente o tipo de estrutura do arquivo
- Usa fragmentação especial para arquivos complexos
- Usa fragmentação padrão para arquivos simples

### ✅ Numeração Sequencial
- Detecta automaticamente o próximo número disponível
- Continua a sequência sem conflitos
- Mantém a estrutura `decisao_XXX.md`

### ✅ Limpeza Automática
- Remove arquivos temporários
- Não deixa lixo no sistema
- Processo limpo e organizado

## ⚠️ Observações Importantes

1. **Backup:** Sempre faça backup do arquivo original
2. **Verificação:** Confirme que a fragmentação está correta
3. **Estrutura:** O arquivo deve seguir os padrões identificados
4. **Permissões:** Certifique-se de ter permissões de escrita

## 🐛 Solução de Problemas

### Problema: Arquivo não encontrado
```bash
❌ Arquivo não encontrado: novo_arquivo.md
```
**Solução:** Verifique o caminho do arquivo

### Problema: Nenhuma decisão encontrada
```bash
Encontrados 0 arquivos fragmentados
```
**Solução:** Verifique se o arquivo segue os padrões esperados

### Problema: Erro de permissão
```bash
PermissionError: [Errno 13] Permission denied
```
**Solução:** Verifique as permissões de escrita no diretório 