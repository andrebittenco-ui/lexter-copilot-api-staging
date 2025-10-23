"""CRUD operations for Benefits service."""

from typing import Dict, List, Optional

import yaml
from pydantic import ValidationError

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import SRC_DIR
from lexter_copilot.services.benefits.schemas import Benefit, BenefitStage


def load_all_benefits() -> Dict[str, Benefit]:
    """
    Carrega todos os benefícios dos arquivos YAML na pasta assets/benefits/.

    Returns:
        Dict[str, Benefit]: Dicionário com os benefícios carregados, onde a chave é o ID do benefício.

    Raises:
        ValidationError: Se algum benefício não estiver em conformidade com o schema.
        FileNotFoundError: Se a pasta de assets não for encontrada.
        yaml.YAMLError: Se houver erro no parsing dos arquivos YAML.
    """
    benefits_dir = SRC_DIR / "services" / "benefits" / "assets" / "benefits"

    if not benefits_dir.exists():
        raise FileNotFoundError(f"Pasta de benefícios não encontrada: {benefits_dir}")

    all_benefits: Dict[str, Benefit] = {}

    # Busca todos os arquivos .yml na pasta
    yaml_files = list(benefits_dir.glob("*.yml"))

    if not yaml_files:
        logger.warning(f"Nenhum arquivo YAML encontrado em {benefits_dir}")
        return all_benefits

    logger.info(f"Carregando benefícios de {len(yaml_files)} arquivos YAML")

    for yaml_file in yaml_files:
        try:
            logger.debug(f"Processando arquivo: {yaml_file.name}")

            with open(yaml_file, "r", encoding="utf-8") as file:
                yaml_data = yaml.safe_load(file)

            if not yaml_data:
                logger.warning(f"Arquivo vazio ou inválido: {yaml_file.name}")
                continue

            # Processa cada benefício no arquivo
            for benefit_id, benefit_data in yaml_data.items():
                try:
                    # Valida se o ID no YAML corresponde ao ID nos dados
                    if benefit_data.get("id") != benefit_id:
                        logger.warning(f"ID inconsistente no arquivo {yaml_file.name}: " f"chave='{benefit_id}', id='{benefit_data.get('id')}'")

                    # Cria o objeto Benefit usando o schema Pydantic
                    benefit = Benefit(**benefit_data)

                    # Verifica se já existe um benefício com o mesmo ID
                    if benefit.id in all_benefits:
                        logger.warning(
                            f"Benefício duplicado encontrado: {benefit.id}. " f"Substituindo anterior por versão do arquivo {yaml_file.name}"
                        )

                    all_benefits[benefit.id] = benefit
                    logger.debug(f"Benefício carregado: {benefit.id}")

                except ValidationError as e:
                    logger.error(f"Erro de validação no benefício '{benefit_id}' do arquivo {yaml_file.name}: {e}")
                    raise
                except Exception as e:
                    logger.error(f"Erro inesperado ao processar benefício '{benefit_id}' do arquivo {yaml_file.name}: {e}")
                    raise

        except yaml.YAMLError as e:
            logger.error(f"Erro no parsing YAML do arquivo {yaml_file.name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Erro inesperado ao processar arquivo {yaml_file.name}: {e}")
            raise

    logger.info(f"Total de benefícios carregados com sucesso: {len(all_benefits)}")
    return all_benefits


def get_benefit_by_id(benefit_id: str) -> Optional[Benefit]:
    """
    Obtém um benefício específico pelo ID.

    Args:
        benefit_id: ID do benefício a ser buscado.

    Returns:
        Optional[Benefit]: O benefício encontrado ou None se não encontrado.
    """
    all_benefits = load_all_benefits()
    return all_benefits.get(benefit_id)


def get_benefits_by_category(category: str) -> List[Benefit]:
    """
    Obtém todos os benefícios de uma categoria específica.

    Args:
        category: Categoria dos benefícios a serem buscados.

    Returns:
        List[Benefit]: Lista de benefícios da categoria.
    """
    all_benefits = load_all_benefits()

    return [benefit for benefit in all_benefits.values() if benefit.category.value.upper() == category.upper()]


def load_all_benefit_stages() -> Dict[str, BenefitStage]:
    """
    Carrega todas as etapas de benefícios dos arquivos YAML na pasta assets/benefit_stages/.

    Returns:
        Dict[str, BenefitStage]: Dicionário com as etapas de benefícios carregadas, onde a chave é o ID da etapa.

    Raises:
        ValidationError: Se alguma etapa não estiver em conformidade com o schema.
        FileNotFoundError: Se a pasta de assets não for encontrada.
        yaml.YAMLError: Se houver erro no parsing dos arquivos YAML.
    """
    benefit_stages_dir = SRC_DIR / "services" / "benefits" / "assets" / "benefit_stages"

    if not benefit_stages_dir.exists():
        raise FileNotFoundError(f"Pasta de etapas de benefícios não encontrada: {benefit_stages_dir}")

    all_benefit_stages: Dict[str, BenefitStage] = {}

    # Busca recursivamente todos os arquivos .yml na pasta e subpastas
    yaml_files = list(benefit_stages_dir.rglob("*.yml"))

    if not yaml_files:
        logger.warning(f"Nenhum arquivo YAML encontrado em {benefit_stages_dir}")
        return all_benefit_stages

    logger.info(f"Carregando etapas de benefícios de {len(yaml_files)} arquivos YAML")

    for yaml_file in yaml_files:
        try:
            logger.debug(f"Processando arquivo de etapa: {yaml_file.name}")

            with open(yaml_file, "r", encoding="utf-8") as file:
                yaml_data = yaml.safe_load(file)

            if not yaml_data:
                logger.warning(f"Arquivo vazio ou inválido: {yaml_file.name}")
                continue

            # Cria o objeto BenefitStage usando o schema Pydantic
            benefit_stage = BenefitStage(**yaml_data)

            # Verifica se já existe uma etapa com o mesmo ID
            if benefit_stage.id in all_benefit_stages:
                logger.warning(
                    f"Etapa de benefício duplicada encontrada: {benefit_stage.id}. " f"Substituindo anterior por versão do arquivo {yaml_file.name}"
                )

            all_benefit_stages[benefit_stage.id] = benefit_stage
            logger.debug(f"Etapa de benefício carregada: {benefit_stage.id}")

        except ValidationError as e:
            logger.error(f"Erro de validação na etapa do arquivo {yaml_file.name}: {e}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Erro no parsing YAML do arquivo {yaml_file.name}: {e}")
            raise
        except Exception as e:
            logger.error(f"Erro inesperado ao processar arquivo {yaml_file.name}: {e}")
            raise

    logger.info(f"Total de etapas de benefícios carregadas com sucesso: {len(all_benefit_stages)}")
    return all_benefit_stages


def get_benefit_stage_by_id(benefit_stage_id: str) -> Optional[BenefitStage]:
    """
    Obtém uma etapa de benefício específica pelo ID.

    Args:
        benefit_stage_id: ID da etapa de benefício a ser buscada.

    Returns:
        Optional[BenefitStage]: A etapa de benefício encontrada ou None se não encontrada.
    """
    all_benefit_stages = load_all_benefit_stages()
    return all_benefit_stages.get(benefit_stage_id)


def get_benefit_stage_by_benefit_and_stage(benefit_id: str, stage: str) -> Optional[BenefitStage]:
    """
    Obtém uma etapa de benefício específica pelo ID do benefício e estágio.

    Args:
        benefit_id: ID do benefício.
        stage: Estágio do claim (ex: "SCREENING", "QUALIFICATION", etc.).

    Returns:
        Optional[BenefitStage]: A etapa de benefício encontrada ou None se não encontrada.
    """
    all_benefit_stages = load_all_benefit_stages()

    for benefit_stage in all_benefit_stages.values():
        if benefit_stage.benefit_id == benefit_id and benefit_stage.stage == stage:
            return benefit_stage

    return None


def get_benefit_stages_by_benefit_id(benefit_id: str) -> List[BenefitStage]:
    """
    Obtém todas as etapas de benefício de um benefício específico.

    Args:
        benefit_id: ID do benefício.

    Returns:
        List[BenefitStage]: Lista de etapas do benefício.
    """
    all_benefit_stages = load_all_benefit_stages()

    return [benefit_stage for benefit_stage in all_benefit_stages.values() if benefit_stage.benefit_id == benefit_id]
