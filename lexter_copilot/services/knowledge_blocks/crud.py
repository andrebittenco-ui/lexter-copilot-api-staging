"""CRUD operations for Knowledge Blocks."""

import random
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from lexter_copilot.services.knowledge_blocks.schemas import KnowledgeBlock


def load_all_knowledge_blocks() -> Dict[str, KnowledgeBlock]:
    """Carrega todos os knowledge blocks dos arquivos YAML."""
    knowledge_blocks = {}
    assets_dir = Path(__file__).parent / "assets"

    # Processa todos os arquivos YAML no diretório assets
    for yaml_file in assets_dir.glob("*.yml"):
        try:
            with open(yaml_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)

            # Processa cada bloco no arquivo YAML
            for code, block_data in data.items():
                block_data["code"] = code
                block_data["file_source"] = yaml_file.name
                knowledge_block = KnowledgeBlock(**block_data)
                knowledge_blocks[code] = knowledge_block

        except Exception as e:
            print(f"Erro ao carregar arquivo {yaml_file}: {e}")

    return knowledge_blocks


knowledge_blocks = load_all_knowledge_blocks()


def get_one(code: str) -> Optional[KnowledgeBlock]:
    """Busca um bloco específico pelo código."""
    return knowledge_blocks.get(code)


def get_many(codes: List[str]) -> List[KnowledgeBlock]:
    """Busca múltiplos blocos pelos códigos."""
    result = []

    for code in codes:
        block = knowledge_blocks.get(code)
        if block:
            result.append(block)

    return result


def get_all() -> List[KnowledgeBlock]:
    """Retorna todos os blocos disponíveis."""
    return list(knowledge_blocks.values())


def format_single_block(block: KnowledgeBlock, max_examples: int = 2, triple_quotes: bool = True) -> str:
    """Formata um único knowledge block com exemplos. Adiciona aspas triplas se triple_quotes=True."""
    formatted = f"\n{'='*50}\n\n"
    formatted += f"📚 {block.name}\n"
    if triple_quotes:
        formatted += "```\n"
    formatted += f"{'-'*50}\n"
    formatted += f"{block.content}\n"

    if block.examples:
        selected_examples = random.sample(block.examples, min(len(block.examples), max_examples))
        formatted += "\n📝 Exemplos:\n"
        for i, example in enumerate(selected_examples, 1):
            formatted += f"{i}. {example}\n"

    if triple_quotes:
        formatted += "```\n"
    formatted += f"{'='*50}\n"
    return formatted


def format_knowledge_blocks_for_prompt(blocks: List[KnowledgeBlock], max_examples_per_block: int = 2) -> str:
    """Formata knowledge blocks para inclusão no prompt com exemplos randomizados."""
    if not blocks:
        return ""

    formatted = "\n📋 DIRETRIZES IMPORTANTES\n"

    # Format each block individually
    for block in blocks:
        formatted += format_single_block(block, max_examples_per_block)

    formatted += "\n✓ Considere estas diretrizes em suas respostas.\n\n"

    return formatted


def format_knowledge_blocks_message(
    blocks: List[KnowledgeBlock],
    max_examples_per_block: int = 2,
    role: str = "developer",
) -> dict:
    """Formats knowledge blocks into a message for LLM."""
    content = format_knowledge_blocks_for_prompt(blocks, max_examples_per_block)
    return {"role": role, "content": content}
