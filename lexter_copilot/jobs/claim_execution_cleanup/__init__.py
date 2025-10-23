"""
Job para cleanup de execuções de claims presas.

Este job detecta execuções em status PROCESSING há mais de 2 horas
e as marca como FAILED, enviando alertas via Slack para a equipe técnica.
"""
