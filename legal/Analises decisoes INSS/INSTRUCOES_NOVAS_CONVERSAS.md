# Instruções para Novas Conversas

## 🎯 COMO USAR EM NOVAS CONVERSAS

### 1. **VERIFICAÇÃO RÁPIDA**
```bash
cd "legal/Analises decisoes INSS"
python3 testar_sistema.py
```

**Resultado esperado:**
```
🎉 SISTEMA FUNCIONANDO CORRETAMENTE!
📋 RESUMO:
   - Scripts: 2 encontrados
   - Decisões: 76 consolidadas
   - Numeração: 1 a 76
   - Módulos: Importação OK
```

### 2. **FRAGMENTAR NOVO ARQUIVO**
```bash
# Verificar decisões existentes
python3 fragmentar_e_adicionar.py --list

# Fragmentar e adicionar novo arquivo
python3 fragmentar_e_adicionar.py "seu_novo_arquivo.md"
```

### 3. **VERIFICAR RESULTADO**
```bash
python3 fragmentar_e_adicionar.py --list
```

## 📁 ESTRUTURA ATUAL

```
legal/Analises decisoes INSS/
├── decisoes_consolidadas/           # 76 decisões (decisao_001.md até decisao_076.md)
├── fragmentar_e_adicionar.py        # Script para adicionar novos arquivos
├── fragmentar_decisoes_consolidado.py # Script consolidado
├── testar_sistema.py                # Script de teste
├── README_FRAGMENTACAO.md          # Documentação completa
├── EXEMPLO_USO.md                  # Exemplo prático
└── INSTRUCOES_NOVAS_CONVERSAS.md   # Este arquivo
```

## 🚀 COMANDOS ESSENCIAIS

```bash
# Testar sistema
python3 testar_sistema.py

# Listar decisões
python3 fragmentar_e_adicionar.py --list

# Fragmentar novo arquivo
python3 fragmentar_e_adicionar.py "arquivo.md"

# Verificar estrutura
ls decisoes_consolidadas/ | head -10
```

## ⚠️ IMPORTANTE

- **Sempre execute `python3 testar_sistema.py` primeiro**
- **Use `fragmentar_e_adicionar.py` para novos arquivos**
- **O sistema detecta automaticamente o próximo número**
- **Arquivos são salvos como `decisao_077.md`, `decisao_078.md`, etc.**

## 📞 EM CASO DE PROBLEMAS

1. **Verificar se está no diretório correto:**
   ```bash
   pwd  # Deve mostrar: .../legal/Analises decisoes INSS
   ```

2. **Verificar se os arquivos existem:**
   ```bash
   ls -la fragmentar_*.py
   ls -la decisoes_consolidadas/ | head -5
   ```

3. **Executar teste completo:**
   ```bash
   python3 testar_sistema.py
   ```

## 🎉 SISTEMA PRONTO PARA USO!

O sistema está configurado e testado. Basta seguir as instruções acima para fragmentar novos arquivos de decisões judiciais. 