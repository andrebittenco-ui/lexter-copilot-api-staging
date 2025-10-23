# Agente / Solução de Confiança

Como lidar com confiança / fazer com que agentes respondam perguntas no meio do caminho como "como posso confiar em vocês?"

## Opção 1: Colocar na memória de todos os agentes


## Opção 2: Uma tool que ele chama e roda
O mesmo agent atual pode escolher usar a tool ou não.

## Opção 3: Agente externo que fica sempre escutando
Chegou chamada > Agente externo > Agente original

## Opção 4: Etapa de definição de Memória

Chegou chamada > Agente de definição de memória > Agente original

Geração das memórias a serem incluidas:
- pode ser via RAG
- pode ser via Agent de definição de memória
- pode ser via dado do contexto (ex.: tipo de processo, etapa do funil, etc)
- pode ser hardcodado no prompt via {{resources/resource_name_key}}

### Exemplo abaixo

#### `dicionario_dos_recursos`
```
[
    {
        "key": "faq_bpc",
        "nome": "FAQ BPC",
        "descricao": "Contém informações detalhadas sobre o Benefício de Prestação Continuada, incluindo critérios de elegibilidade, processo de solicitação e documentação necessária."
    },
    {
        "key": "detalhes_escritorio",
        "nome": "Detalhes do Escritório",
        "descricao": "Informações sobre o escritório, incluindo endereço, horário de funcionamento, contatos e serviços disponíveis presencialmente."
    },
    {
        "key": "politicas_privacidade",
        "nome": "Políticas de Privacidade",
        "descricao": "Documento que explica como os dados dos usuários são coletados, armazenados e utilizados, garantindo transparência e confiança."
    },
    {
        "key": "credenciais_empresa",
        "nome": "Credenciais da Empresa",
        "descricao": "Informações sobre a equipe altamente qualificada, com profissionais experientes e especializados em diversas áreas do direito, além de certificações e histórico da empresa."
    },
    {
        "key": "depoimentos_clientes",
        "nome": "Depoimentos de Clientes",
        "descricao": "Relatos reais de clientes satisfeitos com os serviços prestados, incluindo casos de sucesso e avaliações, com mais de 3.800 clientes atendidos."
    }
]
```

#### Agente de definição de memória

Agent de definição de memória gera o `dynamic_resource_output`

Exemplo de prompt:
```prompt
Com base no dicionario de recursos, responda o uuid dos recursos que são relevantes para a pergunta do usuário.

RECURSOS
'''
{{/resources/dicionario_dos_recursos}}
'''

HISTORICO DA CONVERSA:
'''
{{history_chat}}
'''

FORMATO DO OUTPUT (List[str]):
'''
[
    "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "b2c3d4e5-f6a7-8901-bcde-f23456789012"
]
'''
```

#### Agente original

```prompt original
system:
{{prompt original do agente}}

assistant:
Encotrei esses recursos que podem ser uteis
{{dynamic_resource_output}}
```
