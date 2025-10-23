# Guia Completo para Geração de Áudio em Português Brasileiro - Chirp 3 HD

## Visão Geral

Este guia combina as capacidades técnicas do Google Text-to-Speech Chirp 3 HD com as melhores práticas para criação de áudios naturais em português brasileiro, especialmente para assistentes virtuais em contextos profissionais.

## 1. Configuração Técnica - Chirp 3 HD

### Limitações Importantes do Chirp 3:
- ❌ **Não suporta SSML** (Speech Synthesis Markup Language)
- ✅ **Suporta controles de voz específicos**: pace control, pause control, custom pronunciations
- ✅ **Português brasileiro disponível**: código de idioma `pt-BR`
- ✅ **Múltiplas vozes disponíveis** com características distintas

### Vozes Recomendadas para Português Brasileiro:
- **Femininas**: Achernar, Aoede, Autonoe, Callirrhoe, Despina, Erinome, Gacrux, Kore, Laomedeia, Leda, Pulcherrima, Sulafat, Vindemiatrix, Zephyr
- **Masculinas**: Achird, Algenib, Algieba, Alnilam, Charon, Enceladus, Fenrir, Iapetus, Orus, Puck, Rasalgethi, Sadachbia, Sadaltager, Schedar, Umbriel, Zubenelgenubi

### Formato das Vozes:
```
pt-BR-Chirp3-HD-[NomeVoz]
Exemplo: pt-BR-Chirp3-HD-Leda
```

## 2. Controles de Voz Disponíveis

### 2.1 Controle de Ritmo (Pace Control)
```python
# Valores permitidos: 0.25 a 2.0
speaking_rate = 1.2  # Ligeiramente mais rápido (recomendado para PT-BR)
```

**Recomendações para Português Brasileiro:**
- **0.9-1.0**: Para explicações técnicas ou informações importantes
- **1.1-1.3**: Para conversas naturais (recomendado)
- **1.4-1.6**: Para urgências ou energia extra

### 2.2 Controle de Pausas (Pause Control)
**⚠️ IMPORTANTE**: Pausas só funcionam no campo `markup`, NÃO no campo `text`.

```python
# Tags disponíveis:
"[pause short]"  # Pausa curta
"[pause]"        # Pausa média
"[pause long]"   # Pausa longa
```

### 2.3 Pronúncias Customizadas
Útil para siglas, termos técnicos e nomes próprios brasileiros.

```python
custom_pronunciations = {
    "phrase": "CNIS",
    "phonetic_encoding": "PHONETIC_ENCODING_X_SAMPA",
    "pronunciation": "\"se ni s"
}
```

## 3. Melhores Práticas para Português Brasileiro

### 3.1 Estrutura Obrigatória

**Formato padrão para prompts:**
```
Fale o áudio abaixo como uma atendente brasileira com voz [características], que costuma falar [ritmo] dentro da frase, mas fazer pausas [duração] entre elas. Adicione trejeitos naturais para soar real, forte e competente:
```

**Características recomendadas:**
- **Tom**: forte, natural, simpática, profissional
- **Ritmo**: rápido/normal dentro das frases
- **Pausas**: normais entre frases
- **Estilo**: pessoa real, não locutora

### 3.2 Linguagem Natural Brasileira

#### ✅ Usar:
```
"para a gente conseguir..."
"eu vou precisar de..."
"tá bom?", "beleza?", "né?"
"olha só...", "então..."
"aqui ó:", "tipo assim..."
```

#### ❌ Evitar:
```
"necessitamos de..."
"conforme solicitado..."
"outrossim..."
Termos muito formais/burocráticos
```

### 3.3 Trejeitos Naturais por Contexto

#### Conectores e Organizadores:
- **"Então..."** → introduzir informações importantes
- **"Olha só..."** → chamar atenção
- **"Assim..."** → explicar algo
- **"Ó"** → apresentar lista: "são esses aqui ó:"
- **"Aí"** → conectar ideias: "Aí também preciso de..."

#### Confirmações:
- **"tá?"** / **"tá bom?"** → confirmar entendimento
- **"né?"** → buscar concordância
- **"beleza?"** → confirmar acordo
- **"combinado?"** → fechar acordo

### 3.4 Tratamento de Termos Técnicos

**Sempre explicar siglas:**
```
✅ "o CNIS... que a gente chama de 'cê-nis'"
✅ "o extrato do INSS... que é o instituto"
✅ "BPC-Loas... que é o benefício"
```

## 4. Estrutura de Áudio Profissional

### 4.1 Abertura
```
Oi [Nome]! Então, [contexto]...
```

### 4.2 Corpo
1. **Explicar necessidade**
2. **Listar informações** (com explicações)
3. **Dar opções quando possível**
4. **Usar linguagem inclusiva**

### 4.3 Fechamento
```
Você consegue [ação]? [Como fazer] + confirmação amigável
```

## 5. Implementação com Pausas Estratégicas

### 5.1 Usando Markup para Pausas Naturais
```python
markup_text = """
Oi Lucas! [pause short] Então, com as informações que você me passou, [pause]
já deixei o contrato pronto para darmos andamento no seu pedido do BPC-Loas.
[pause short] Acabei de enviar para o seu WhatsApp, [pause] tudo bem?
"""
```

### 5.2 Ritmo Recomendado
- **speaking_rate: 1.2** → Para conversas naturais
- **speaking_rate: 1.0** → Para informações importantes
- **speaking_rate: 1.4** → Para urgências

## 6. Exemplo Completo de Configuração

```python
# Configuração recomendada para assistente brasileiro
voice_config = {
    "language_code": "pt-BR",
    "name": "pt-BR-Chirp3-HD-Leda"  # Voz feminina natural
}

audio_config = {
    "audio_encoding": "MP3",
    "speaking_rate": 1.2  # Ritmo natural brasileiro
}

# Para textos com pausas
input_markup = {
    "markup": "Texto com [pause] pausas estratégicas"
}

# Para textos simples
input_text = {
    "text": "Texto sem pausas especiais"
}
```

## 7. Casos de Uso Específicos

### 7.1 Urgências
```python
speaking_rate = 1.4
markup = "Oi! [pause short] É meio urgente, preciso que você..."
```

### 7.2 Explicações Técnicas
```python
speaking_rate = 1.0
markup = "Deixa eu explicar melhor... [pause] O processo funciona assim..."
```

### 7.3 Tranquilização
```python
speaking_rate = 1.1
markup = "Fica tranquilo, [pause short] é normal mesmo... [pause] a gente resolve isso."
```

## 8. Checklist de Qualidade

Antes de gerar o áudio, verificar:

- [ ] Linguagem natural brasileira?
- [ ] Termos técnicos explicados?
- [ ] Pausas estratégicas inseridas?
- [ ] Tom profissional mas acessível?
- [ ] Trejeitos naturais apropriados?
- [ ] Ritmo adequado ao contexto?
- [ ] Chamada para ação clara?

## 9. Limitações e Workarounds

### 9.1 Sem SSML - Use Markup
```python
# ❌ Não funciona:
"<break time='1s'/>"

# ✅ Use instead:
"[pause long]"
```

### 9.2 Controle de Ênfase
Como não há SSML, use recursos textuais:
```python
# Para dar ênfase
"É MUITO importante..."
"Olha só... isso aqui é fundamental..."
```

### 9.3 Pontuação para Ritmo
```python
# Use pontuação estratégica
"Então... vamos lá!"          # Pausa dramática
"Olha, é assim:"              # Pausa introdutória
"Beleza? Combinado então."    # Pausas de confirmação
```

## 10. Formatos de Saída Suportados

### Streaming:
- ALAW, MULAW, OGG_OPUS, PCM

### Batch:
- ALAW, MULAW, MP3, OGG_OPUS, PCM

**Recomendado para assistentes**: MP3 (melhor compatibilidade) ou OGG_OPUS (melhor qualidade/tamanho)

---

**Resultado esperado**: Áudios que soam como uma pessoa brasileira real, competente e acessível, ideal para assistentes virtuais profissionais.
