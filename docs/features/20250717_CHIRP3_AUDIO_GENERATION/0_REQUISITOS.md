# Chirp 3 HD Voices - Geração de Áudio

## Objetivo

Implementar o modelo Chirp 3 HD voices da GCP como uma nova opção de geração de áudio TTS (Text-to-Speech), oferecendo vozes de alta qualidade com características conversacionais naturais e suporte a controles avançados de fala.

## Contexto

O Chirp 3 HD voices representa a mais recente geração de tecnologia Text-to-Speech da Google, oferecendo:

- **Qualidade Superior**: Vozes altamente realistas com ressonância emocional
- **Controles Avançados**: Pace control, pause control e pronunciações customizadas
- **Múltiplas Vozes**: 30+ opções com características distintas
- **Suporte Multilíngue**: Incluindo português brasileiro (pt-BR)

## Esquema/Estrutura

### Configurações do Cliente
```python
# Client Configuration
chirp3_client = texttospeech.TextToSpeechClient()

# Voice Configuration
voice_config = {
    "language_code": "pt-BR",
    "name": "pt-BR-Chirp3-HD-{voice_name}",  # e.g., Kore, Charon, etc.
}

# Audio Configuration
audio_config = {
    "audio_encoding": "LINEAR16",
    "sample_rate_hertz": 24000,
    "speaking_rate": 1.1,  # Pace control (0.25x - 2x)
}
```

### Estrutura de Agente de Transformação
```python
class Chirp3MessageAgent:
    """Agent responsável por transformar mensagens em formato otimizado para Chirp 3"""

    def transform_message(
        self,
        message: str,
        instructions: str,
        speaking_style: str = "conversational"
    ) -> str:
        """
        Transforma mensagem aplicando técnicas de prompt engineering específicas do Chirp 3:
        - Pontuação estratégica para ritmo natural
        - Inserção de pausas conversacionais
        - Formatação para fluidez
        - Aplicação de controles de voz específicos
        """
```

### Vozes Disponíveis (Chirp 3 HD)
- **Femininas**: Achernar, Aoede, Autonoe, Callirrhoe, Despina, Erinome, Gacrux, Kore, Laomedeia, Leda, Pulcherrima, Sulafat, Vindemiatrix, Zephyr
- **Masculinas**: Achird, Algenib, Algieba, Alnilam, Charon, Enceladus, Fenrir, Iapetus, Orus, Puck, Rasalgethi, Sadachbia, Sadaltager, Schedar, Umbriel, Zubenelgenubi

## Requisitos Funcionais

### 1. Agente de Transformação de Mensagem
- **RF001**: Transformar mensagens aplicando prompt engineering específico do Chirp 3
- **RF002**: Adicionar pontuação estratégica para ritmo natural (vírgulas, reticências, hífens)
- **RF003**: Inserir pausas conversacionais usando markup tags: `[pause]`, `[pause short]`, `[pause long]`
- **RF004**: Aplicar técnicas de escrita conversacional (contrações, linguagem informal)
- **RF005**: Quebrar sentenças complexas em frases mais naturais
- **RF006**: Aplicar disfluências controladas para naturalidade (`bem...`, `então...`)

### 2. Gerador de Áudio Chirp 3
- **RF007**: Integrar com Google Cloud Text-to-Speech API v1beta1
- **RF008**: Suportar configuração de voice (30+ vozes disponíveis)
- **RF009**: Implementar pace control (0.25x - 2x speed)
- **RF010**: Suportar pause control via markup tags
- **RF011**: Converter output para formato WAV compatível com WhatsApp
- **RF012**: Aplicar aceleração de áudio opcional (mantendo configuração atual)

### 3. Integração no Sistema
- **RF013**: Adicionar Chirp 3 na estratégia de fallback do sistema
- **RF014**: Configurar feature flag `CHIRP3_AUDIO_GENERATION`
- **RF015**: Integrar cliente no `clients.py`
- **RF016**: Adicionar logging e alertas Slack para falhas
- **RF017**: Manter compatibilidade com pipeline existente

## Casos de Uso

### Caso de Uso 1: Geração de Áudio Conversacional
```python
# Input
message = "Olá! Como posso ajudar você hoje? Temos várias opções disponíveis."
instructions = "Fale de forma amigável e profissional"

# Agent Processing
transformed = agent.transform_message(message, instructions)
# Output: "Olá! Como posso ajudar você hoje? Bem... temos várias opções disponíveis."

# Audio Generation
audio_path = generate_audio_chirp3(
    message_str=transformed,
    voice_name="Kore",  # Voz feminina conversacional
    accelerate_ratio=1.1
)
```

### Caso de Uso 2: Mensagem com Pausas Estratégicas
```python
# Input
message = "Aguarde um momento enquanto verifico suas informações."
instructions = "Adicione pausas para criar expectativa"

# Agent Processing
transformed = agent.transform_message(message, instructions)
# Output: "Aguarde um momento... [pause long] enquanto verifico suas informações."
```

### Caso de Uso 3: Fallback Strategy
```python
# Sistema tenta providers na ordem:
# 1. ElevenLabs (primary)
# 2. Chirp 3 (secondary)
# 3. Gemini (tertiary)
# 4. OpenAI (fallback)
```

## DOs e DON'Ts

### DOs ✅
1. **Use prompt engineering específico**: Aproveite as capacidades conversacionais do Chirp 3
2. **Aplique pontuação estratégica**: Use vírgulas, reticências e hífens para ritmo natural
3. **Configure vozes apropriadas**: Escolha vozes que combinem com o contexto (profissional vs. casual)
4. **Use controles de velocidade**: Ajuste speaking_rate conforme necessário (1.0-1.3x recomendado)
5. **Implemente pausas naturais**: Use markup tags para pausas estratégicas
6. **Mantenha logging detalhado**: Registre transformações e configurações para debug
7. **Teste diferentes vozes**: Experimente vozes para diferentes casos de uso

### DON'Ts ❌
1. **Não use SSML tradicional**: Chirp 3 HD não suporta SSML, use controles próprios
2. **Não ignore os controles de voz**: Pace e pause control são diferenciais importantes
3. **Não sobrecarregue com pausas**: Uso excessivo pode prejudicar a naturalidade
4. **Não escolha vozes aleatoriamente**: Cada voz tem características específicas
5. **Não ignore o contexto brasileiro**: Otimize para português brasileiro conversacional
6. **Não pule o agente de transformação**: A qualidade depende da formatação adequada
7. **Não misture controles**: Use markup OU text input, não ambos simultaneamente

## Roadmap/Próximos Passos

### Fase 1: Implementação Base
- [ ] Implementar agente de transformação de mensagem
- [ ] Criar gerador de áudio Chirp 3
- [ ] Integrar cliente GCP Text-to-Speech
- [ ] Adicionar ao sistema de fallback

### Fase 2: Otimizações
- [ ] Configurar feature flags específicos por voz
- [ ] Implementar cache de transformações
- [ ] Otimizar escolha automática de voz baseada no contexto
- [ ] Adicionar métricas de qualidade de áudio

### Fase 3: Avançado
- [ ] Implementar custom pronunciations para termos técnicos
- [ ] Criar perfis de voz por tipo de mensagem
- [ ] Adicionar streaming synthesis para mensagens longas
- [ ] Implementar A/B testing entre vozes

## Dependências Técnicas

```python
# Dependências necessárias
google-cloud-texttospeech>=2.16.0  # Client para Chirp 3
google-api-core>=2.11.0            # Core API support
protobuf>=4.0.0                    # Protocol buffers
```

## Configurações de Ambiente

```bash
# Variáveis de ambiente necessárias
GOOGLE_CLOUD_PROJECT=<project_id>
GOOGLE_APPLICATION_CREDENTIALS=<path_to_service_account>
CHIRP3_AUDIO_GENERATION=true  # Feature flag
CHIRP3_DEFAULT_VOICE=Kore     # Voz padrão
CHIRP3_SPEAKING_RATE=1.1      # Velocidade padrão
```
