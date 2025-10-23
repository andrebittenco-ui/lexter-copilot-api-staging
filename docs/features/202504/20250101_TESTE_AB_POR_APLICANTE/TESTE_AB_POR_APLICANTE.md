# Testes A/B por Aplicante

## Visão Geral

Este documento descreve a implementação de testes A/B (experimentos) por aplicante no sistema Lexter Copilot. A funcionalidade permite atribuir usuários a diferentes grupos de teste para avaliar variações em fluxos de conversação, prompts, ou outros aspectos do sistema.

## Implementação

### Armazenamento de Dados

Os dados de participação em testes A/B são armazenados no modelo `ApplicantConfig` como um dicionário de experimentos. Cada experimento é identificado por uma chave única e contém informações sobre o grupo ao qual o aplicante foi atribuído.

Adicionalmente, implementamos uma entidade dedicada `ABTestParticipation` para otimizar consultas e melhorar a escalabilidade do sistema.

### Modelo de Dados

#### ApplicantConfig (Modelo Existente)

O modelo `ApplicantConfig` foi estendido para incluir um campo `ab_tests`:

```python
class ApplicantConfig(DynamoItem):
    company_id: str
    phone_number: str
    prefers_audio: bool = False
    voice_config: VoiceConfig = Field(default_factory=VoiceConfig)
    audio_config: AudioConfig = Field(default_factory=AudioConfig)
    created_at: datetime = Field(default_factory=datetime.now)
    dynamic_status: str = Field(default="")
    ab_tests: Dict[str, str] = Field(default_factory=dict)
```

#### ABTestParticipation (Novo Modelo)

Para otimizar consultas e melhorar a escalabilidade, criamos uma entidade dedicada para registrar a participação de aplicantes em testes A/B:

```python
class ABTestParticipation(DynamoItem):
    company_id: str
    test_id: str
    applicant_phone: str
    group_id: str
    assigned_at: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def _set_keys(self) -> "ABTestParticipation":
        ```Configura as chaves do DynamoDB.```
        # Chave primária: permite buscar participação por aplicante e teste
        self.pk = f"ABTEST_PART#{self.company_id}#{self.applicant_phone}"
        self.sk = f"TEST#{self.test_id}"

        # GSI1: permite buscar todos os aplicantes em um grupo específico
        self.gsi1_pk = f"ABTEST#{self.company_id}#{self.test_id}"
        self.gsi1_sk = f"GROUP#{self.group_id}#{self.applicant_phone}"

        # GSI2: permite buscar todos os testes de um aplicante
        self.gsi2_pk = f"APPLICANT#{self.company_id}#{self.applicant_phone}"
        self.gsi2_sk = f"TEST#{self.test_id}"

        return self
```

Esta abordagem oferece várias vantagens:

1. **Consultas Eficientes**: Você pode facilmente consultar:
   - Todos os testes em que um aplicante está participando
   - Todos os aplicantes em um grupo específico de um teste
   - A participação específica de um aplicante em um teste

2. **Escalabilidade**: O objeto `ApplicantConfig` não cresce indefinidamente com o número de testes

3. **Histórico**: Você tem um registro claro de quando cada atribuição ocorreu

4. **Análise de Dados**: Facilita a extração de dados para análises mais complexas

### Uso na Aplicação

No arquivo `__init__.py`, a atribuição de testes A/B é implementada da seguinte forma:

```python
def assign_ab_test(
    self,
    company_id: str,
    applicant_phone_number: str,
    test_id: str,
    groups: List[str],
    weights: Optional[List[float]] = None,
) -> str:
    ```
    Atribui um aplicante a um grupo de teste A/B e registra a participação.

    Args:
        company_id: ID da empresa
        applicant_phone_number: Número de telefone do aplicante
        test_id: Identificador único do teste A/B
        groups: Lista de grupos possíveis (ex: ["control", "variant_a", "variant_b"])
        weights: Pesos de probabilidade para cada grupo (opcional)

    Returns:
        str: O grupo atribuído ao aplicante
    ```
    table = get_table()

    # Verifica se o aplicante já está participando deste teste
    participation = ab_test_participation_crud.get_participation(
        table, company_id, applicant_phone_number, test_id
    )

    if participation:
        # Retorna o grupo existente se o aplicante já estiver atribuído
        return participation.group_id

    # Atribui o aplicante a um grupo com base nos pesos
    if weights and len(weights) == len(groups):
        group = random.choices(groups, weights=weights, k=1)[0]
    else:
        group = random.choice(groups)

    # Registra a participação do aplicante no teste A/B
    new_participation = ABTestParticipation(
        company_id=company_id,
        test_id=test_id,
        applicant_phone=applicant_phone_number,
        group_id=group
    )

    ab_test_participation_crud.create_participation(table, new_participation)

    # Atualiza as métricas do teste A/B
    try:
        ab_test_crud.increment_group_count(table, company_id, test_id, group)
    except Exception as e:
        logger.warning(f"Falha ao atualizar métricas de teste A/B: {e}")

    # Manter também no ApplicantConfig para compatibilidade com código existente
    try:
        applicant_config = config_crud.get_applicant_config(table, company_id, applicant_phone_number)

        if not applicant_config:
            applicant_config = ApplicantConfig(
                company_id=company_id,
                phone_number=applicant_phone_number,
                ab_tests={test_id: group}
            )
            config_crud.insert_applicant_config(table, applicant_config)
        else:
            if not hasattr(applicant_config, "ab_tests") or not applicant_config.ab_tests:
                update_data = {"ab_tests": {test_id: group}}
            else:
                update_data = {"ab_tests": {**applicant_config.ab_tests, test_id: group}}

            config_crud.update_applicant_config(table, company_id, applicant_phone_number, update_data)
    except Exception as e:
        logger.warning(f"Falha ao atualizar ApplicantConfig: {e}")

    return group

def get_ab_test_group(
    self,
    company_id: str,
    applicant_phone_number: str,
    test_id: str,
    default_group: str = "control"
) -> str:
    ```
    Recupera o grupo de teste A/B ao qual um aplicante está atribuído.

    Args:
        company_id: ID da empresa
        applicant_phone_number: Número de telefone do aplicante
        test_id: Identificador único do teste A/B
        default_group: Grupo padrão caso o aplicante não esteja atribuído

    Returns:
        str: O grupo ao qual o aplicante está atribuído ou o grupo padrão
    ```
    try:
        table = get_table()

        # Primeiro tenta buscar da entidade dedicada
        participation = ab_test_participation_crud.get_participation(
            table, company_id, applicant_phone_number, test_id
        )

        if participation:
            return participation.group_id

        # Fallback para o método antigo (ApplicantConfig)
        applicant_config = config_crud.get_applicant_config(table, company_id, applicant_phone_number)

        if applicant_config and hasattr(applicant_config, "ab_tests") and test_id in applicant_config.ab_tests:
            return applicant_config.ab_tests[test_id]

        return default_group
    except Exception as e:
        logger.warning(f"Erro ao recuperar grupo de teste A/B: {e}")
        return default_group
```

## Exemplo de Uso

### Atribuição de Grupo

```python
# No método skill_predict ou em outro ponto apropriado
test_id = "new_triage_flow_2023_10"
groups = ["control", "variant_a"]
weights = [0.5, 0.5]  # 50% para cada grupo

# Atribuir o aplicante a um grupo
group = self.assign_ab_test(
    company_id=input_.header_args.company_id,
    applicant_phone_number=input_.header_args.session_id,
    test_id=test_id,
    groups=groups,
    weights=weights
)

# Usar o grupo para personalizar o comportamento
if group == "control":
    current_agent = self.front_desk
else:  # variant_a
    current_agent = self.new_front_desk
```

### Consulta de Grupo

```python
# Verificar a qual grupo o aplicante pertence
group = self.get_ab_test_group(
    company_id=input_.header_args.company_id,
    applicant_phone_number=input_.header_args.session_id,
    test_id="new_triage_flow_2023_10"
)

# Personalizar comportamento com base no grupo
if group == "variant_a":
    # Lógica específica para a variante A
    system_prompt = system_prompt.replace("{{greeting}}", "Olá! Como posso ajudar hoje?")
else:
    # Lógica para o grupo de controle
    system_prompt = system_prompt.replace("{{greeting}}", "Bem-vindo ao nosso serviço!")
```

## Considerações

1. **Consistência**: Uma vez atribuído a um grupo, o aplicante permanece nele para garantir uma experiência consistente.

2. **Monitoramento**: Implemente métricas para acompanhar o desempenho de cada grupo de teste.

3. **Limpeza de Dados**: Considere implementar um mecanismo para limpar testes A/B antigos do banco de dados.

4. **Fallback**: Em caso de erro, o sistema deve usar um grupo padrão para garantir que a experiência do usuário não seja interrompida.

5. **Abordagem Híbrida**: Mantemos a compatibilidade com o código existente enquanto implementamos uma estrutura mais robusta para o futuro.

## Implementação no Banco de Dados

### Schema para Testes A/B

Para gerenciar os testes A/B de forma eficiente, utilizamos três modelos principais:

1. **ABTest** - Armazena a definição dos testes
2. **ABTestMetrics** - Armazena métricas agregadas sobre os testes
3. **ABTestParticipation** - Armazena a relação entre aplicantes e testes

#### Schema do ABTest

```python
class ABTest(DynamoItem):
    company_id: str
    test_id: str
    name: str
    description: str = ""
    groups: List[str]
    weights: Optional[List[float]] = None
    is_active: bool = True
    start_date: datetime = Field(default_factory=datetime.now)
    end_date: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def _set_keys(self) -> "ABTest":
        ```Configura as chaves do DynamoDB.```
        self.pk = f"ABTEST#{self.company_id}"
        self.sk = f"TEST#{self.test_id}"
        self.gsi1_pk = "ABTEST"
        self.gsi1_sk = f"{self.is_active}#{self.company_id}#{self.test_id}"
        return self
```

#### Schema do ABTestMetrics

```python
class ABTestMetrics(DynamoItem):
    company_id: str
    test_id: str
    group_id: str
    applicant_count: int = 0
    conversion_count: int = 0
    updated_at: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def _set_keys(self) -> "ABTestMetrics":
        ```Configura as chaves do DynamoDB.```
        self.pk = f"ABTEST#{self.company_id}"
        self.sk = f"METRICS#{self.test_id}#{self.group_id}"
        self.gsi1_pk = f"ABTEST_METRICS#{self.test_id}"
        self.gsi1_sk = f"{self.company_id}#{self.group_id}"
        return self
```

### Operações CRUD para Testes A/B

Seguindo o padrão existente para `ApplicantConfig`, implementamos as seguintes operações CRUD para gerenciar testes A/B:

#### Operações para ABTest

```python
# lexter_copilot/crud/ab_test.py

from datetime import datetime
from typing import List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.schemas.ab_test import ABTest, ABTestMetrics


def create_ab_test(table, ab_test: ABTest) -> bool:
    ```
    Cria um novo teste A/B no banco de dados.
    ```
    try:
        return base.insert_item(table, ab_test)
    except Exception as e:
        logger.exception(f"Erro ao criar teste A/B: {e}")
        raise


def get_ab_test(table, company_id: str, test_id: str) -> Optional[ABTest]:
    ```
    Recupera um teste A/B específico do banco de dados.
    ```
    try:
        response = table.get_item(Key={"PK": f"ABTEST#{company_id}", "SK": f"TEST#{test_id}"})
        item = response.get("Item")
        return ABTest(**item) if item else None
    except Exception as e:
        logger.exception(f"Erro ao recuperar teste A/B: {e}")
        raise


def list_active_ab_tests(table, company_id: Optional[str] = None) -> List[ABTest]:
    ```
    Lista todos os testes A/B ativos, opcionalmente filtrados por empresa.
    ```
    try:
        if company_id:
            response = table.query(
                IndexName="GSI1",
                KeyConditionExpression="#gsi1pk = :gsi1pk AND begins_with(#gsi1sk, :prefix)",
                ExpressionAttributeNames={
                    "#gsi1pk": "GSI1_PK",
                    "#gsi1sk": "GSI1_SK"
                },
                ExpressionAttributeValues={
                    ":gsi1pk": "ABTEST",
                    ":prefix": f"TRUE#{company_id}"
                }
            )
        else:
            response = table.query(
                IndexName="GSI1",
                KeyConditionExpression="#gsi1pk = :gsi1pk AND begins_with(#gsi1sk, :prefix)",
                ExpressionAttributeNames={
                    "#gsi1pk": "GSI1_PK",
                    "#gsi1sk": "GSI1_SK"
                },
                ExpressionAttributeValues={
                    ":gsi1pk": "ABTEST",
                    ":prefix": "TRUE#"
                }
            )

        return [ABTest(**item) for item in response.get("Items", [])]
    except Exception as e:
        logger.exception(f"Erro ao listar testes A/B ativos: {e}")
        raise


def update_ab_test(table, company_id: str, test_id: str, update_data: dict) -> bool:
    ```
    Atualiza um teste A/B existente.
    ```
    try:
        # Adiciona timestamp de atualização
        update_data["updated_at"] = datetime.now()

        # Atualiza o item
        base.update_item(
            table,
            update_data,
            PK=f"ABTEST#{company_id}",
            SK=f"TEST#{test_id}"
        )
        return True
    except Exception as e:
        logger.exception(f"Erro ao atualizar teste A/B: {e}")
        raise


def deactivate_ab_test(table, company_id: str, test_id: str) -> bool:
    ```
    Desativa um teste A/B (marca como inativo e define data de término).
    ```
    try:
        update_data = {
            "is_active": False,
            "end_date": datetime.now(),
            "updated_at": datetime.now()
        }

        # Atualiza o item
        base.update_item(
            table,
            update_data,
            PK=f"ABTEST#{company_id}",
            SK=f"TEST#{test_id}"
        )

        # Também precisa atualizar o GSI1_SK para refletir o status inativo
        ab_test = get_ab_test(table, company_id, test_id)
        if ab_test:
            ab_test.is_active = False
            ab_test.end_date = update_data["end_date"]
            ab_test.updated_at = update_data["updated_at"]
            # Isso vai recalcular as chaves GSI
            create_ab_test(table, ab_test)

        return True
    except Exception as e:
        logger.exception(f"Erro ao desativar teste A/B: {e}")
        raise
```

#### Operações para ABTestMetrics

```python
def increment_group_count(table, company_id: str, test_id: str, group_id: str) -> bool:
    ```
    Incrementa o contador de aplicantes para um grupo específico de teste A/B.
    ```
    try:
        # Verifica se o registro de métricas já existe
        response = table.get_item(
            Key={"PK": f"ABTEST#{company_id}", "SK": f"METRICS#{test_id}#{group_id}"}
        )

        if "Item" in response:
            # Atualiza o contador existente
            table.update_item(
                Key={"PK": f"ABTEST#{company_id}", "SK": f"METRICS#{test_id}#{group_id}"},
                UpdateExpression="SET applicant_count = applicant_count + :inc, updated_at = :now",
                ExpressionAttributeValues={
                    ":inc": 1,
                    ":now": datetime.now().isoformat()
                }
            )
        else:
            # Cria um novo registro de métricas
            metrics = ABTestMetrics(
                company_id=company_id,
                test_id=test_id,
                group_id=group_id,
                applicant_count=1
            )
            base.insert_item(table, metrics)

        return True
    except Exception as e:
        logger.exception(f"Erro ao incrementar contador de grupo: {e}")
        raise


def get_test_metrics(table, test_id: str) -> List[ABTestMetrics]:
    ```
    Recupera métricas para todos os grupos de um teste A/B específico.
    ```
    try:
        response = table.query(
            IndexName="GSI1",
            KeyConditionExpression="#gsi1pk = :gsi1pk",
            ExpressionAttributeNames={
                "#gsi1pk": "GSI1_PK"
            },
            ExpressionAttributeValues={
                ":gsi1pk": f"ABTEST_METRICS#{test_id}"
            }
        )

        return [ABTestMetrics(**item) for item in response.get("Items", [])]
    except Exception as e:
        logger.exception(f"Erro ao recuperar métricas de teste A/B: {e}")
        raise


def get_company_test_metrics(table, company_id: str, test_id: str) -> List[ABTestMetrics]:
    ```
    Recupera métricas para todos os grupos de um teste A/B de uma empresa específica.
    ```
    try:
        response = table.query(
            KeyConditionExpression="#pk = :pk AND begins_with(#sk, :prefix)",
            ExpressionAttributeNames={
                "#pk": "PK",
                "#sk": "SK"
            },
            ExpressionAttributeValues={
                ":pk": f"ABTEST#{company_id}",
                ":prefix": f"METRICS#{test_id}"
            }
        )

        return [ABTestMetrics(**item) for item in response.get("Items", [])]
    except Exception as e:
        logger.exception(f"Erro ao recuperar métricas de teste A/B da empresa: {e}")
        raise
```

#### Operações para ABTestParticipation

```python
# lexter_copilot/crud/ab_test_participation.py

from datetime import datetime
from typing import List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.schemas.ab_test import ABTestParticipation


def create_participation(table, participation: ABTestParticipation) -> bool:
    ```
    Registra a participação de um aplicante em um teste A/B.
    ```
    try:
        return base.insert_item(table, participation)
    except Exception as e:
        logger.exception(f"Erro ao registrar participação em teste A/B: {e}")
        raise


def get_participation(table, company_id: str, applicant_phone: str, test_id: str) -> Optional[ABTestParticipation]:
    ```
    Recupera a participação de um aplicante em um teste A/B específico.
    ```
    try:
        response = table.get_item(
            Key={
                "PK": f"ABTEST_PART#{company_id}#{applicant_phone}",
                "SK": f"TEST#{test_id}"
            }
        )
        item = response.get("Item")
        return ABTestParticipation(**item) if item else None
    except Exception as e:
        logger.exception(f"Erro ao recuperar participação em teste A/B: {e}")
        raise


def list_applicant_participations(table, company_id: str, applicant_phone: str) -> List[ABTestParticipation]:
    ```
    Lista todos os testes A/B em que um aplicante está participando.
    ```
    try:
        response = table.query(
            IndexName="GSI2",
            KeyConditionExpression="#gsi2pk = :gsi2pk",
            ExpressionAttributeNames={
                "#gsi2pk": "GSI2_PK"
            },
            ExpressionAttributeValues={
                ":gsi2pk": f"APPLICANT#{company_id}#{applicant_phone}"
            }
        )

        return [ABTestParticipation(**item) for item in response.get("Items", [])]
    except Exception as e:
        logger.exception(f"Erro ao listar participações do aplicante: {e}")
        raise


def list_group_participants(table, company_id: str, test_id: str, group_id: str) -> List[ABTestParticipation]:
    ```
    Lista todos os aplicantes em um grupo específico de um teste A/B.
    ```
    try:
        response = table.query(
            IndexName="GSI1",
            KeyConditionExpression="#gsi1pk = :gsi1pk AND begins_with(#gsi1sk, :prefix)",
            ExpressionAttributeNames={
                "#gsi1pk": "GSI1_PK",
                "#gsi1sk": "GSI1_SK"
            },
            ExpressionAttributeValues={
                ":gsi1pk": f"ABTEST#{company_id}#{test_id}",
                ":prefix": f"GROUP#{group_id}"
            }
        )

        return [ABTestParticipation(**item) for item in response.get("Items", [])]
    except Exception as e:
        logger.exception(f"Erro ao listar participantes do grupo: {e}")
        raise
```

### Exemplo de Uso na API

```python
# lexter_copilot/api/ab_test.py

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status

from lexter_copilot.auth import schemas as auth_schemas
from lexter_copilot.auth.middleware import UserAuthMiddleware
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_table
from lexter_copilot.core.router import LoggerRouteHandler
from lexter_copilot.crud import ab_test as ab_test_crud
from lexter_copilot.schemas.ab_test import ABTest, ABTestMetrics

router = APIRouter(
    prefix="/ab-test",
    route_class=LoggerRouteHandler,
    tags=["A/B Testing"],
)
auth_middleware = UserAuthMiddleware()


@router.post(
    "",
    response_model=ABTest,
    status_code=status.HTTP_201_CREATED,
)
async def create_ab_test(
    request: Request,
    ab_test: ABTest,
    _=Depends(auth_middleware),
) -> ABTest:
    ```Cria um novo teste A/B```
    try:
        auth_context = request.state.auth_context
        ab_test.company_id = auth_context.company_id

        table = get_table()
        ab_test_crud.create_ab_test(table, ab_test)
        return ab_test
    except Exception as e:
        logger.error(f"Erro ao criar teste A/B: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao criar teste A/B",
        )


@router.get(
    "",
    response_model=List[ABTest],
    status_code=status.HTTP_200_OK,
)
async def list_active_ab_tests(
    request: Request,
    _=Depends(auth_middleware),
) -> List[ABTest]:
    ```Lista todos os testes A/B ativos para a empresa```
    try:
        auth_context = request.state.auth_context

        table = get_table()
        return ab_test_crud.list_active_ab_tests(table, auth_context.company_id)
    except Exception as e:
        logger.error(f"Erro ao listar testes A/B: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao listar testes A/B",
        )


@router.get(
    "/{test_id}/metrics",
    response_model=List[ABTestMetrics],
    status_code=status.HTTP_200_OK,
)
async def get_test_metrics(
    request: Request,
    test_id: str,
    _=Depends(auth_middleware),
) -> List[ABTestMetrics]:
    ```Obtém métricas para um teste A/B específico```
    try:
        auth_context = request.state.auth_context

        table = get_table()
        return ab_test_crud.get_company_test_metrics(table, auth_context.company_id, test_id)
    except Exception as e:
        logger.error(f"Erro ao obter métricas de teste A/B: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao obter métricas de teste A/B",
        )


@router.put(
    "/{test_id}/deactivate",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def deactivate_ab_test(
    request: Request,
    test_id: str,
    _=Depends(auth_middleware),
) -> bool:
    ```Desativa um teste A/B```
    try:
        auth_context = request.state.auth_context

        table = get_table()
        return ab_test_crud.deactivate_ab_test(table, auth_context.company_id, test_id)
    except Exception as e:
        logger.error(f"Erro ao desativar teste A/B: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao desativar teste A/B",
        )


@router.get(
    "/{test_id}/participants/{group_id}",
    status_code=status.HTTP_200_OK,
)
async def list_group_participants(
    request: Request,
    test_id: str,
    group_id: str,
    _=Depends(auth_middleware),
):
    ```Lista todos os aplicantes em um grupo específico de um teste A/B```
    try:
        auth_context = request.state.auth_context

        table = get_table()
        participants = ab_test_participation_crud.list_group_participants(
            table, auth_context.company_id, test_id, group_id
        )

        # Retorna apenas os números de telefone para simplificar
        return {
            "test_id": test_id,
            "group_id": group_id,
            "participants": [p.applicant_phone for p in participants]
        }
    except Exception as e:
        logger.error(f"Erro ao listar participantes do grupo: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao listar participantes do grupo",
        )
```
