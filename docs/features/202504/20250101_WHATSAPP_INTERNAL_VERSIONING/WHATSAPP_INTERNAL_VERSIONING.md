# Sobre Versionamento do Agent de Whatsapp Internal

Sobre agente da pasta `agents/communication/whatsapp_internal/`

Contexto:
- Muitas pessoas potencialmente trabalhando no mesmo agente. Nesse caso, versionar no nivel agente estava gerando retrabalho e conflitos.

Sugestões:
- Fazer versionamento dentro do agent. Novo agent apenas se for mudança mais estrutural. Algumas sugestões:
    - Quebrar em pastas
    - Documentar feature flags (e enviar PRs da documentacao no canal)
    - Acrescentar log das feature flags de whatsapp-internal
    - (?) Ver melhor forma de visualizar todas as flags e nao em if elses no codigo
