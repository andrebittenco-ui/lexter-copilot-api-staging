# Reuniao sobre otimização das peças com jurídico

## PRINCIPAIS PROBLEMAS

Peças
- [DONE] Méritos não ipsis litteris (redigir não recebia o ipsis litteris)
- [DONE] Estratégia da narrativa do mérito não usando exatamente os artigos da estratégia macro
- [DONE] Conectivos repetitivos
- [DONE] Citação de DOCS com ID randômico e não com numeração
- [DONE] Sentindo falta do pedido da intimação do advogado no capítulo do pedido
- [DONE] Primeira ocorrencia dos termos padrao deve ser contextualizado e colocar o termo entre parenteses
- [DONE] Rerodar previdenciario apos ajuste
- [DOING] Check and reprocess if output higher than a given threshold
- [DOING] Rodar para casos aleatorios coletados no langfuse (ja adicionados os IDs)
    - Gerar o output para comparacao
- Rodar avaliacao macro dos casos coletados no langfuse
- Gerar alguma forma de CSV consolidado que permita ver melhor os resultados e evolucao
- Criar forma de avaliacao do output final, permitindo comparacao entre diferentes versoes
    - Ou seja, testes intermediarios vs. testes finais
- Incorporar jurisprudencia
- Integrar com Luiz
- Teste com pecas de referencia
- Etapas de filtragem serem por ID
- Validar output e reprocessar caso seja necessário

QA
- Avaliação do endereçamento
- Artigo para propositura da ação


## Categorias de Validação de Dados do Endereçamento

- ✅ VALIDO: Dado fornecido pelo cliente e IA utilizou corretamente
- 🔄 PLACEHOLDER: Dado não fornecido pelo cliente e IA utilizou um placeholder
- ❌ INVÁLIDO: IA preencheu incorretamente, independente de dado fornecido pelo cliente
