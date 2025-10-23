# Serviços Externos

Este documento lista os serviços externos utilizados pela API Lexter Copilot, incluindo suas rotas, configurações e funcionalidades.

## Copilot API

URL Base: `https://copilot-api.lexter.ai/api`

Serviço responsável pelo gerenciamento de casos e solicitantes no sistema Lexter.

### Rotas

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `internal/cases/by-phone-number` | Obter casos pelo número de telefone e ID da empresa |
| GET | `internal/cases/{case_id}/full` | Obter informações detalhadas sobre um caso específico |
| PUT | `internal/cases/internal/{case_id}` | Atualizar o resumo de um caso |
| GET | `internal/applicants/by-phone-number` | Obter dados do solicitante pelo número de telefone e ID da empresa |
| GET | `internal/applicants/` | Obter dados de solicitantes para uma empresa específica |
| PATCH | `internal/applicants/by-phone-number` | Atualizar informações do solicitante |

## BSP Server API

URL Base: `https://bsp-connection-server.lexter.ai/api`

Serviço que gerencia conexões de chat e mensagens, incluindo integração com WhatsApp.

### Rotas

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `chats` | Obter todos os chats para uma empresa específica |
| GET | `chats/byEndClientNumber/{phone_number}` | Obter um chat específico pelo ID da empresa e número de telefone do solicitante |
| PATCH | `chats/update` | Atualizar um chat com os dados fornecidos |
| GET | `chats/messages` | Obter mensagens para um chat específico |
| PUT | `cases/{case_id}` | Atualizar o resumo de um caso |
| PATCH | `chats/lead-stage` | Atualizar o estágio de lead de um chat |

## Users API

URL Base: `https://api.lexter.ai/api/v1`

Serviço para gerenciamento de usuários e empresas no sistema Lexter.

### Rotas

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `users/{user_id}` | Obter informações detalhadas de um usuário específico |
| GET | `companies/{company_id}` | Obter informações detalhadas de uma empresa específica |
| GET | `admin/users` | Obter informações de usuários com filtros (ex: por email) |

## Admin API

URL Base: `https://api.lexter.ai/api/v1`

Serviço responsável pela autenticação e autorização de usuários e administradores.

### Rotas

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `authorizations/admin` | Verificar autenticação de administrador e obter dados básicos |
| GET | `admin/users` | Obter detalhes de usuários (com parâmetro userId ou email) |
| GET | `authorizations/products` | Verificar autorização de acesso a produtos específicos |
