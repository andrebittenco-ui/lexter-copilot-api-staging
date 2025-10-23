# Flywheel de Agentes

## Contexto:
Como criar o flywheel dos nossos agents / tools / knowledge blocks / support docs?

## Objetivo:
Otimizar nosso processo de pegar os problemas dos agentes de forma estruturada para melhorar nossos agentes

## Processo:
- Coleta de feedback / metadados
    - Tanto manual quanto automático
- Geração de insights
- Geração de nova versão
- Teste automatizado de nova versão
- Deploy com roteamento
- Avaliação posterior

## Cenario
- Alguem viu um comportamento ruim e deu feedback
- Agente tenta processar centenas de conversas para ver se exiuste tal problema e ve % de ocorrencia.
- Tendo X casos, vira o caso de teste desse tipo de situacao
- Com base nos X casos, usa Y dos casos para gerar nova versao
- Testa nova versao em cima dos X-Y casos
- Deploy do novo caso e monitora

## Contexto
- Langfuse possui solucao de `Dataset`, que permite marcar `Generations` especificos para um determinado `Dataset`
    - Os `Generations` sao num nivel mais tecnico, por exemplo, selecao das memorias dinamicas, etc...
    - O Dataset serve para ter cenarios "dificeis", para darmos um expected output

## Sugestao inicial

### Coleta de feedbacks
- "icone" ou "..." na mensagem, permite acesso rapido a um link para langfuse ja no trace / generation correto
- times de ops podem adicionar chamadas ruins em um dataset, alterando o output com o expected output certo
    - necessario treinamento
    - definicao dos datasets pode ir evoluindo com o tempo
- Dataset deve ter items todos do mesmo "agent"

### Eval da solucao atual
- Mantem o input, com novo output, roda N vezes no dataset inteiro e ve % de acerto

```report eval dataset
## Eval Dataset FRont DEsk sugerindo reuniao
- Agent: front desk
- Version: 1.0
- 5 items (5 generation_ids)
- 40% de erro
```

### Geração de nova versão e novo eval
- Nova versão do `dataset_item.input`, alterando a mesma coisa em todos os `dataset_items`
- Script para rodar o eval em cima dos novos inputs
- Por fim, ao ver que alguma alteração melhora o `eval`, gerar nova versão do agente

TODOs:
- [@ivan] Avaliar o Langfuse com o Eval e ver se faz sentido atualizar
- Disponibilizar o langfuse url na plataforma para cada chamada
    - Adicinoar um `Msg.langfuse_trace_id` e aceitar esse campo a mais nas rotas de send message
    - Mostrar no front um link para acessar o langfuse
- Cadastrar todos no langfuse
    - Todo time tech, comercial, juridico e produto
- Fazer um fluxo completo para um determinado agente para entender melhor o processo
