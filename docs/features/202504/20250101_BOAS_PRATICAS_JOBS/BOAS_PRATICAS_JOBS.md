# Boas Práticas e Aprendizados para Configuração dos Jobs

## Práticas Essenciais

- **Distribuição Temporal**: Não acumular todos os envios para primeira hora do dia. Ideal para reduzir risco de tomar banimento.
- **Indexação**: Verificar indexação dos filtros para otimizar busca, principalmente para jobs recorrentes.

## Configurações Recomendadas

### Frequência
- **Intervalo mínimo**: 15 minutos para jobs de follow-up
- **Evitar alta frequência**: Jobs muito frequentes (< 5 min) podem causar sobrecarga

### Horário de Execução
- **Horário comercial**: 7h às 23h (horário de Brasília)
- **Conversão UTC**: 10h às 02h (dia seguinte) UTC para horário brasileiro
- **Cron expression exemplo**: `cron(*/15 10-23,0-2 ? * MON-FRI *)`

### Distribuição de Carga
- Executar em janelas espalhadas ao longo do horário comercial
- Evitar acúmulo no início do expediente (7h da manhã)
- Considerar lógica baseada no horário da primeira mensagem para distribuição natural
