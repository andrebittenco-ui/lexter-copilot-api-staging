from enum import Enum


class ApiType(str, Enum):
    AZURE = "azure"
    OPEN_AI = "open_ai"
    LITE_LLM = "lite_llm"


class EndpointName(str, Enum):
    AZURE_DEVELOPMENT = "azure-development"
    AZURE_PRODUCTION = "azure-production"
    AZURE_PRODUCTION_AUSTRALIA_EAST = "azure-production-australia-east"
    AZURE_PRODUCTION_CANADA_EAST = "azure-production-canada-east"
    AZURE_PRODUCTION_FRANCE_CENTRAL = "azure-production-france-central"
    AZURE_PRODUCTION_JAPAN_EAST = "azure-production-japan-east"
    AZURE_PRODUCTION_NORTH_CENTRAL_US = "azure-production-north-central-us"
    AZURE_PRODUCTION_SWEDEN_CENTRAL = "azure-production-sweden-central"
    AZURE_PRODUCTION_SWITZERLAND_NORTH = "azure-production-switzerland-north"
    AZURE_PRODUCTION_UK_SOUTH = "azure-production-uk-south"
    AZURE_PRODUCTION_INDIA_SOUTH = "azure-production-india-south"
    AZURE_PRODUCTION_NORWAY_EAST = "azure-production-norway-east"
    AZURE_STAGING = "azure-staging"
    AZURE_PRODUCTION_US_EAST_2 = "azure-production-us-east-2"
    AZURE_PRODUCTION_US_WEST = "azure-production-us-west"
    AZURE_PRODUCTION_US_WEST_3 = "azure-production-us-west-3"
    AZURE_PRODUCTION_US_SOUTH_CENTRAL = "azure-production-us-south-central"
    OPENAI = "openai"
    LITE_LLM = "lite-llm"
    LITE_LLM_GCP = "lite-llm-gcp"


# Used for Input validation
class InputModel(str, Enum):
    GPT_35_TURBO = "gpt-35-turbo"  # Lite LLM
    GPT_4 = "gpt-4"
    GPT_4o = "gpt-4o"  # Lite LLM
    GPT_4_128K_PREVIEW = "gpt-4-128k-preview"
    GPT_4_VISION_PREVIEW = "gpt-4-vision-preview"
    GEMINI_PRO = "gemini-pro-vertex"  # Lite LLM
    GPT_4_TURBO = "gpt-4-turbo"  # Lite LLM
    LLAMA_3_INSTRUCT = "llama-3-instruct"  # Lite LLM
    GEMINI_PRO_FLASH = "gemini-1.5-flash"


class ProcessType(Enum):
    COMPLETION = "completion"
    TRANSCRIPTION = "transcription"
