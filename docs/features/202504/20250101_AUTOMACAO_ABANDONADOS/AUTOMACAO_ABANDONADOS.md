# Automação processamento de Abandonos

- Pegar todos os atendimentos com status de Abandonado, remover os que foram processados, e processar eles usando o agente de `abandonment_classification`
- Rodar 1x ao dia, de madrugada

- Como o lambda tem timeout, o job que roda e verifica quais abandonos devem ser processados, deve iniciar uma skill execution para cada applicant phone number a ser atualizado

Motivacoes:
- Desacoplar a parte de Analytics da parte operacional (bsp)
- Dataset ideal para analisar abandonos nao eh necessariamente o de eventos, mas sim o abandono por aplicante
    - Mesmo se um aplicante abandonou, voltou e abandonou novamente, soh nos interessa o ultimo dos abandonos


## Schema

```python
class AbandonClassification(BaseModel_):
    """Base model for abandoned chat classification"""

    company_id: str
    applicant_phone_number: str
    reason: str
    reason_details: str = ""
    previous_lead_stage: str = ""
    last_applicant_event_timestamp: datetime
    timestamp: datetime = Field(default_factory=datetime.now)
    is_abandoned: bool = True
```

Plano / TODO:
- [X] Adicionar a entidade de abandonos na tabela de QA
- [X] (opcional) prepreencher a tabela usando a query do passado, para nao precisar reprocessar
- [X] fazer com que o agente de classificacao de abandono faca um upsert do abandono toda vez que for executado para um company-applicant
- [] criar job diario que processa os applicants abandonados que ainda nao foram classificados
    - `should_update_chat_lead_stage` como `False`
        - soh eh necessario o upsert na tabela de qa, nao precisa dar o sync com o bsp
- [] `briefer?` analytics de abandonos usando a tabela de abandonclassification de qa
    - a partir daqui, os abandonos no applicant event nao serao mais utilizados
- [] `lexter-whatsapp-server-bsp` parar de chamar o agente de classificacao de abandono apos cada abandono
- [] atualizar para que o agente de classificacao de abandono nao atualize mais o chat_lead_stage
- [X] `data-lake` adicionar etl da tabela do lexter-copilot-api-qa no datalake (mesma estrutura do `etl_lexter_bsp.py`)


# Melhorias pensando em casos de desabandonos

## REVERTER DESABANDONADOS

```python
def revert_desabandonados()
```

```sql
SELECT
	company_id,
	applicant_phone_number
FROM silver_bsp.chat AS ch
INNER JOIN silver_lexter_copilot_production.abandoned_class AS ac ON
	ac.company_id = ch.company_id
	AND ac.applicant_phone_number = ch.applicant_phone_number
	AND ac.is_abandoned is true
WHERE ch.leadstage != 'Abandonado'
```


## PROCESSAR NOVOS ABANDONADOS

```python
def process_abandoned()
```

```sql
with last_applicant_event (
	SELECT
		applicant,
		MAX(timestamp)
	FROm applicant_events
	GROUP BY 1
)
SELECT
*
FROM silver_bsp.chat AS ch
INNER JOIN last_applicant_event AS i ON i.applicant = ch.applicant
LEFT JOIN silver_lexter_copilot_production.abandoned_class AS ac ON
	ac.company_id = ch.company_id
	AND ac.applicant_phone_number = ch.applicant_phone_number
	AND ac.last_applicant_event_timestamp >= last_applicant_event.timestamp
WHERE ch.leadstage = 'Abandonado'
AND ac.company IS NULL
```

# Cenario
A) Triagem > Abandonado > Triagem

B)Triagem > Abandonado > Triagem > Abandonado
