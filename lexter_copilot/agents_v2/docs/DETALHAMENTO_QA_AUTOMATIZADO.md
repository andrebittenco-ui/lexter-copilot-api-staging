## QA Automatizado

- Elencar principais problemas
- Montar prompts para tentar identificar os principais problemas

## Como pensar na validacao automatica

### Peca vs. ela mesma
- Exemplos:
    - Repetição de méritos
    - Repetição de artigos em vários méritos
    - Inversão de Polo
    - Méritos banais ou com argumentos fracos

### Peca vs. outra peça (ou gabarito)
- Exemplos:
    - "Compare o capítulo de fatos da sua peça com o capítulo de fatos do gabarito" e retorne...
        - a lista de diferenças
        - a lista de argumentos usados
        - a lista de argumentos não usados
        - a lista de argumentos usados de forma inadequada
        - a lista de argumentos não usados de forma inadequada

Quando formos pensar nas validações automáticas, podemos gerar para o jurídico um CSV com os fragmentos que poderiam ser utilizados para a validação.

Exemplo de campos:
- id_processo
- nome e dados do autor
- input do usuario
- resumo do caso
- sessoes
    - endereçamento
    - partes
    - fatos
    - méritos (lista)
    - pedidos
    - outros

[Exemplo para inverção de polo](https://docs.google.com/spreadsheets/d/1zet6DIp-F87Vn79Op6xkyfApu0ta9qvOsXzVMpTmTnc/edit?gid=0#gid=0)

```csv
nome_campo, valor_campo
id_processo, 2024.001.123456-7
nome_autor, Maria da Silva
input_usuario, "João entrou em minha padaria e roubou 5 pães"
resumo_caso, "Cliente relata que no dia 15/01/2024 o réu João entrou em sua padaria e furtou 5 pães franceses do balcão"
enderecamento, "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA VARA CÍVEL DA COMARCA..."
partes, "MARIA DA SILVA, brasileira, comerciante, CPF 123.456.789-00... vs JOÃO PEREIRA, brasileiro, desempregado..."
fatos, "No dia 15 de janeiro de 2024, por volta das 14h, o réu entrou no estabelecimento comercial da autora..."
merito_1, "Da Configuração do Crime de Furto - Art. 155 do Código Penal"
merito_2, "Do Dano Material - Prejuízo com os produtos furtados"
merito_3, "Do Dano Moral - Abalo psicológico e constrangimento sofrido"
merito_4, "Da Necessidade de Medidas Preventivas"
merito_5, "Da Tutela de Urgência"
pedidos, "a) Condenação do réu ao pagamento de R$ 25,00 referente aos pães furtados..."
outros, "Provas: Câmeras de segurança, depoimento de testemunhas..."
```

```
system_prompt: "Voce eh um advogado que analisa um caso. O caso é do {nome_autor} sobre {input_usuario}"
user_prompt: "Verifique se o {merito_1} possui texto em favor do {nome_autor}"
```


## Processo de validação e deploy
- Objetivo não é validar se o output é perfeito, ou mesmo quais todos os problemas no detalhe
- Objetivo é validar se a nova versão é melhor que a anterior e se não tem nenhum erro **novo** grosseiro que dê para ser ajustado.

- Comparar a versão antiga com a nova e avaliar como:
    - claramente melhor
    - melhor, mas com ressalvas
    - pior
    - drasticamente pior
    - Obs: Poderia (ou até deveria) fazer como teste cego.
- Identificar ajustes necessários e ver quais fazem sentido implementar e quais voltam o pipeline de priorização
