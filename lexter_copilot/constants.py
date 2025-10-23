# Agent IDs
INTENT_CLF_AGENT_ID = "1_watto_litigando_direito_substantivo"
FALLBACK_DEFAULT_AGENT_ID = "2_chewbacca_probatorio"
RECONSTRUCTION_INITIAL_PETITION_STRATEGY_AGENT_ID = "reconstruction_strategy_initial_petition_v1"

# TABLE
PK = "pk"
SK = "sk"
GSI1 = "gsi1"
GSI1_PK = "gsi1_pk"
GSI1_SK = "gsi1_sk"

RESERVED_KEYWORDS = ["text", "group", "name", "status", "type", "size", "source", "location", "error", "result"]

# Available Pieces
CIVIL_PIECES = ["Petição Inicial", "Contestação", "Réplica", "Apelação"]

LABOR_PIECES = ["Reclamação Trabalhista", "Contestação Trabalhista", "Réplica Trabalhista", "Recurso Ordinário"]

AVAILABLE_PIECES = CIVIL_PIECES + LABOR_PIECES
