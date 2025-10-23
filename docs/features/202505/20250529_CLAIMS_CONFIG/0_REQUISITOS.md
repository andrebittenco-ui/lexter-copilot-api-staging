# Claims Config

## Objetivo

Criar o serviço de `ClaimConfig` equivalente ao `ApplicantConfig` para suportar a integração da Lia na plataforma nova.

## Contexto
- `Partner` <> `Company`
- `User` <> `User`
- `Claim` agora engloba antigos `Ticket`, `Applicant`, `Case` e `Chat`
- Usar `claim_id` ao invés de `applicant_phone_number`

## Esquema

| Entidade | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| ClaimConfig | "CLAIM#{partner_id}" | "CONFIG#{claim_id}" | "CLAIM_CONFIG" | "{timestamp}#{claim_id}" |

## Entidades

### ClaimConfig
Configuração de claim para partners, equivalente ao ApplicantConfig:
- `partner_id`: Identificador do partner (equivalente ao company_id)
- `claim_id`: Identificador único do claim (equivalente ao phone_number)
- `prefers_audio`: Preferência por áudio (boolean, default: false)
- `voice_config`: Configuração de voz
  - `language_code`: Código do idioma (default: "pt-BR")
  - `name`: Nome da voz (default: "pt-BR-Standard-C")
- `audio_config`: Configuração de áudio
  - `audio_encoding`: Codificação de áudio (default: "OGG_OPUS")
  - `effects_profile_id`: Perfil de efeitos (default: ["telephony-class-application"])
- `created_at`: Timestamp de criação
- `dynamic_status`: Status dinâmico (string, default: "")
- `dynamic_status_by_lead_stage`: Status dinâmico por estágio do lead (dict)
  - Chave: nome do estágio
  - Valor: objeto LeadStageStatus contendo:
    - `lead_stage`: Nome do estágio
    - `order`: Ordem do estágio (int, default: timestamp atual)
    - `content`: Conteúdo do status

## Padrões de Acesso

### Operações Primárias
- Obter configuração específica de claim:
  ```
  PK="CLAIM#{partner_id}" AND SK="CONFIG#{claim_id}"
  ```
- Listar todas as configurações de claim de um partner:
  ```
  PK="CLAIM#{partner_id}"
  ```

### Operações GSI
- Listar todas as configurações de claim cronologicamente:
  ```
  GSI1_PK="CLAIM_CONFIG"
  ```
- Listar configurações de claim dentro de um intervalo de datas:
  ```
  GSI1_PK="CLAIM_CONFIG" AND GSI1_SK BETWEEN {start_date} AND {end_date}
  ```
- Obter últimas 10 configurações de claim para um claim_id específico entre partners:
  ```
  GSI1_PK="CLAIM_CONFIG" AND GSI1_SK contains "{claim_id}"
  LIMIT 10, ScanIndexForward=False
