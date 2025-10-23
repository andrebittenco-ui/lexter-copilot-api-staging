# Objetivo
- Queremos fazer a Lia poder mandar múltiplas mensagens para soar mais natural e objetiva

## Contexto
- Idealmente, não queremos fazer múltiplas chamadas de LLM sequenciais por questão de custo e simplicidade operacional
    - Talvez definir um marcador de quebra de mensagens que o LLM deve incluir e, incluindo, usamos esse marcador para quebrar em múltiplos envios.

## Análise Técnica da Função `send_laas_message_with_audio_support`

### Complexidades Identificadas

1. **Múltiplos Fluxos de Envio**:
   - **Template de Reativação**: Quando passou >23h45m desde última mensagem do usuário
   - **Mensagens com Anexos**: Quando tem `document_id` e `message_type`
   - **Mensagens de Áudio**: Quando `prefers_audio=True`
   - **Mensagens de Texto**: Fluxo padrão

2. **Processamento de Conteúdo**:
   - Função `clean_interview_message()` remove padrões como "### Grupo X:"
   - Conteúdo é limpo antes do envio
   - Marcadores de quebra podem ser afetados pela limpeza

3. **Integrações Externas**:
   - `laas_client.get_messages()` para verificar última mensagem do usuário
   - `laas_client.send_template_message()` para reativação
   - `laas_client.send_message()` para envio normal
   - `generate_audio_with_fallback()` para gerar áudio
   - `laas_documents_pipeline_client.upload_document()` para upload de áudio

## Recomendações de Implementação

### 1. Marcador de Quebra
- **Usar**: `|||` como marcador de quebra
- **Motivo**: Simples, improvável de aparecer naturalmente, fácil de identificar
- **Posição**: Implementar detecção ANTES da limpeza de conteúdo

### 2. Ponto de Implementação
- **Local**: Modificar `send_laas_message()` no arquivo `base.py` (linha ~1218)
- **Motivo**: Interceptar antes de chamar `send_laas_message_with_audio_support()`
- **Benefício**: Mantém toda a lógica complexa intacta

### 3. Tratamento por Tipo de Fluxo

#### 3.1 Mensagens de Texto (Fluxo Padrão)
- ✅ **Implementar quebra**: Dividir conteúdo e enviar múltiplas mensagens
- **Delay**: 0.5-1s entre mensagens para garantir ordem
- **Limpeza**: Aplicar `clean_interview_message()` em cada parte

#### 3.2 Mensagens com Template de Reativação
- ❌ **NÃO implementar quebra**: Templates não suportam quebra
- **Comportamento**: Usar apenas primeira parte da mensagem
- **Fallback**: Se falhar, usar quebra normal

#### 3.3 Mensagens de Áudio
- ❌ **NÃO implementar quebra**: Áudio é gerado como arquivo único
- **Comportamento**: Concatenar partes antes de gerar áudio
- **Alternativa**: Gerar múltiplos arquivos de áudio (mais complexo)

#### 3.4 Mensagens com Anexos
- ❌ **NÃO implementar quebra**: Anexos têm fluxo especial
- **Comportamento**: Usar apenas primeira parte da mensagem
- **Justificativa**: Evitar complexidade desnecessária

### 4. Algoritmo Proposto

```python
def send_laas_message(self, output_message: dict):
    """Send message via LaaS client with message break support."""
    message_content = output_message["content"]

    # Verificar se deve quebrar mensagem
    if "|||" in message_content:
        # Dividir em partes
        parts = [part.strip() for part in message_content.split("|||") if part.strip()]

        # Verificar se é caso especial (áudio ou anexo)
        if (self.claim_cfg_mem.claim_config.prefers_audio or
            hasattr(self, 'document_id') or
            hasattr(self, 'message_type')):
            # Não quebrar: concatenar partes
            combined_content = " ".join(parts)
            send_laas_message_with_audio_support(
                claim_id=self.claim_id,
                message_content=combined_content,
                agent_name=self.current_agent.name,
                prefers_audio=self.claim_cfg_mem.claim_config.prefers_audio,
            )
        else:
            # Quebrar: enviar múltiplas mensagens
            for part in parts:
                send_laas_message_with_audio_support(
                    claim_id=self.claim_id,
                    message_content=part,
                    agent_name=self.current_agent.name,
                    prefers_audio=False,  # Força texto para quebra
                )
                time.sleep(0.5)  # Delay para garantir ordem
    else:
        # Fluxo normal sem quebra
        send_laas_message_with_audio_support(
            claim_id=self.claim_id,
            message_content=message_content,
            agent_name=self.current_agent.name,
            prefers_audio=self.claim_cfg_mem.claim_config.prefers_audio,
        )
```

### 5. Impactos e Considerações

#### 5.1 Compatibilidade
- ✅ **Mantém**: Todos os fluxos existentes funcionam
- ✅ **Preserva**: Lógica de áudio, templates, anexos
- ✅ **Não quebra**: Mensagens sem marcador continuam iguais

#### 5.2 Performance
- ✅ **Sem custo LLM**: Quebra acontece no envio
- ⚠️ **Múltiplas chamadas**: Mais calls para LaAS Core API
- ⚠️ **Delay adicional**: 0.5s por mensagem extra

#### 5.3 Limitações
- ❌ **Áudio**: Não quebra mensagens de áudio
- ❌ **Templates**: Não quebra templates de reativação
- ❌ **Anexos**: Não quebra mensagens com anexos

### 6. Instruções para Agentes

```text
INSTRUÇÕES DE COMUNICAÇÃO:
- Mantenha respostas curtas e objetivas
- Use verbos de ação: "Me informe", "Responda", "Confirme", "Diga-me"
- Dê feedback positivo quando o cliente responde: "Perfeito!", "Entendi!", "Ótimo!"
- Quebre informações longas em mensagens separadas usando "|||"
- Use instruções práticas em vez de explicações longas

EXEMPLO DE USO DO MARCADOR:
"Perfeito! Entendi seu caso.|||Agora preciso de algumas informações:|||Me informe seu nome completo, por favor."

RESULTADO: 3 mensagens separadas
1. "Perfeito! Entendi seu caso."
2. "Agora preciso de algumas informações:"
3. "Me informe seu nome completo, por favor."
```

### 7. Testes Necessários

1. **Mensagens de texto**: Quebra funcionando corretamente
2. **Mensagens de áudio**: Não quebra, concatena partes
3. **Templates de reativação**: Não quebra, usa primeira parte
4. **Mensagens com anexos**: Não quebra, usa primeira parte
5. **Limpeza de conteúdo**: Marcador sobrevive ao `clean_interview_message()`
6. **Ordem das mensagens**: Delay garante ordem correta
7. **Fallback**: Comportamento quando quebra falha

### 8. Próximos Passos

1. **Implementar** algoritmo no método `send_laas_message()`
2. **Testar** todos os fluxos identificados
3. **Adicionar** instruções nos agentes relevantes
4. **Monitorar** performance e comportamento
5. **Ajustar** delays e comportamentos conforme necessário
