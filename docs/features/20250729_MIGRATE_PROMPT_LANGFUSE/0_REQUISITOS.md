# Gerenciamento de Prompts via Langfuse

## Contexto
Precisamos mover os prompts dos nossos agentes para o Langfuse. Com isso poderemos dar poder para outras equipes (Negócios, Marketing, Jurídico) controlarem quais prompts serão usados em produção.
Também será possível ter uma visibilidade melhor dos prompts sem depender de código.

## Objetivo
Criar estrutura de código que permita enviar, recuperar, alterar, promover, prompts salvos no Langfuse.

## Output Final
Prompts sendo salvos e gerenciados via Langfuse, sem alterar funcionamento atual dos agents.

# DECISÕES
No Langfuse, as variáveis/placeholders não podem conter números ou outros caracteres além do alfabeto e underscores/underline "_" portanto:
1. Por esse motivo, o padrão de nomenclatura das nossas memórias no Langfuse ficou: `_memory_NOME_DA_MEMORIA`
2.  O método `get_langfuse_prompt` implementado em `lexter_copilot/schemas/whatsapp.py` transcreve essa nomenclatura para a padrão esperada pelos Agents (`/memory/NOME_DA_MEMORIA`)
3. Outras variáveis, contando que se atenham a regra de caracteres acima são processadas normalmente.
