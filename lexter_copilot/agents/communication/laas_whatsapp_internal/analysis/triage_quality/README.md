- Create Quality Csv: cria o dataset com o predict do modelo. Está com paralelismo usando 8 threads. Rodar com: poetry run python -m lexter_copilot.agents.communication.whatsapp.analysis.triage_quality.create_quality_csv
- Analysis: Arquivo com o crosstab e os erros feitos pelo modelo.

Obs: Não estamos salvando o .csv final, mas caso mande rodar com os prompts que já foram rodados, o processamento vai bater no Cache e não gerar custos extras de LLM.
