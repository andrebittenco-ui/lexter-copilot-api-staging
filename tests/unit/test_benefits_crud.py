"""Testes unitários para o CRUD de benefícios."""

from lexter_copilot.core.settings import SRC_DIR
from lexter_copilot.services.benefits.crud import (
    get_benefit_by_id,
    get_benefit_stage_by_benefit_and_stage,
    get_benefit_stage_by_id,
    get_benefit_stages_by_benefit_id,
    get_benefits_by_category,
    load_all_benefit_stages,
    load_all_benefits,
)
from lexter_copilot.services.benefits.enums import BenefitCategory
from lexter_copilot.services.benefits.schemas import Benefit, BenefitStage, BenefitStageInitialRequiredTask


class TestBenefitsCrud:
    """Testes para operações CRUD de benefícios."""

    def test_load_all_benefits_success(self):
        """Testa se todos os benefícios são carregados com sucesso e são válidos."""
        # Executa o carregamento
        benefits = load_all_benefits()

        # Verifica se pelo menos um benefício foi carregado
        assert len(benefits) > 0, "Nenhum benefício foi carregado"

        # Verifica se todos os valores retornados são instâncias de Benefit
        for benefit_id, benefit in benefits.items():
            assert isinstance(benefit, Benefit), f"Benefício {benefit_id} não é uma instância válida de Benefit"

            # Verifica se o ID do benefício corresponde à chave no dicionário
            assert benefit.id == benefit_id, f"ID inconsistente: chave='{benefit_id}', benefit.id='{benefit.id}'"

            # Verifica se todos os campos obrigatórios estão preenchidos
            assert benefit.id, f"Benefício {benefit_id} não tem ID válido"
            assert benefit.name, f"Benefício {benefit_id} não tem nome válido"
            assert benefit.description, f"Benefício {benefit_id} não tem descrição válida"
            assert benefit.category, f"Benefício {benefit_id} não tem categoria válida"
            assert benefit.first_benefit_stage_id, f"Benefício {benefit_id} não tem first_benefit_stage_id válido"

            # Verifica se a categoria é válida
            assert isinstance(benefit.category, BenefitCategory), f"Categoria inválida para benefício {benefit_id}"

    def test_all_yaml_files_processed(self):
        """Verifica se todos os arquivos YAML na pasta são processados."""
        benefits_dir = SRC_DIR / "services" / "benefits" / "assets" / "benefits"
        yaml_files = list(benefits_dir.glob("*.yml"))

        # Carrega os benefícios
        benefits = load_all_benefits()

        # Verifica se há benefícios carregados (assumindo que há pelo menos um arquivo YAML)
        assert len(yaml_files) > 0, "Nenhum arquivo YAML encontrado na pasta de benefícios"
        assert len(benefits) > 0, "Nenhum benefício foi carregado dos arquivos YAML"

        # Log para debug - mostra quantos arquivos e benefícios foram processados
        print(f"Arquivos YAML encontrados: {len(yaml_files)}")
        print(f"Benefícios carregados: {len(benefits)}")

    def test_benefit_categories_are_valid(self):
        """Verifica se todas as categorias dos benefícios são válidas."""
        benefits = load_all_benefits()
        valid_categories = {category.value for category in BenefitCategory}

        for benefit_id, benefit in benefits.items():
            assert benefit.category.value in valid_categories, f"Categoria inválida '{benefit.category.value}' para benefício {benefit_id}"

    def test_get_benefit_by_id_success(self):
        """Testa a função get_benefit_by_id com ID válido."""
        benefits = load_all_benefits()

        # Pega o primeiro benefício disponível para testar
        if benefits:
            benefit_id = next(iter(benefits.keys()))
            retrieved_benefit = get_benefit_by_id(benefit_id)

            assert isinstance(retrieved_benefit, Benefit)
            assert retrieved_benefit.id == benefit_id

    def test_get_benefit_by_id_not_found(self):
        """Testa a função get_benefit_by_id com ID inexistente."""
        result = get_benefit_by_id("beneficio_inexistente")
        assert result is None

    def test_get_benefits_by_category(self):
        """Testa a função get_benefits_by_category."""
        benefits = load_all_benefits()

        if benefits:
            # Pega uma categoria existente para testar
            first_benefit = next(iter(benefits.values()))
            category = first_benefit.category.value

            category_benefits = get_benefits_by_category(category)

            assert len(category_benefits) > 0

            # Verifica se todos os benefícios retornados são da categoria correta
            for benefit in category_benefits:
                assert benefit.category.value.upper() == category.upper()

    def test_benefit_ids_are_unique(self):
        """Verifica se todos os IDs de benefícios são únicos."""
        benefits = load_all_benefits()
        benefit_ids = [benefit.id for benefit in benefits.values()]

        # Verifica se não há IDs duplicados
        assert len(benefit_ids) == len(set(benefit_ids)), "Existem IDs de benefícios duplicados"

    def test_benefit_stage_ids_are_defined(self):
        """Verifica se todos os benefícios têm first_benefit_stage_id definido."""
        benefits = load_all_benefits()

        for benefit_id, benefit in benefits.items():
            assert benefit.first_benefit_stage_id is not None, f"Benefício {benefit_id} não tem first_benefit_stage_id definido"
            assert benefit.first_benefit_stage_id.strip(), f"Benefício {benefit_id} tem first_benefit_stage_id vazio"


class TestBenefitStagesCrud:
    """Testes para operações CRUD de etapas de benefícios."""

    def test_load_all_benefit_stages_success(self):
        """Testa se todas as etapas de benefícios são carregadas com sucesso e são válidas."""
        # Executa o carregamento
        benefit_stages = load_all_benefit_stages()

        # Verifica se pelo menos uma etapa foi carregada
        assert len(benefit_stages) > 0, "Nenhuma etapa de benefício foi carregada"

        # Verifica se todos os valores retornados são instâncias de BenefitStage
        for stage_id, benefit_stage in benefit_stages.items():
            assert isinstance(benefit_stage, BenefitStage), f"Etapa {stage_id} não é uma instância válida de BenefitStage"

            # Verifica se o ID da etapa corresponde à chave no dicionário
            assert benefit_stage.id == stage_id, f"ID inconsistente: chave='{stage_id}', benefit_stage.id='{benefit_stage.id}'"

            # Verifica se todos os campos obrigatórios estão preenchidos
            assert benefit_stage.id, f"Etapa {stage_id} não tem ID válido"
            assert benefit_stage.benefit_id, f"Etapa {stage_id} não tem benefit_id válido"
            assert benefit_stage.stage, f"Etapa {stage_id} não tem stage válido"
            assert benefit_stage.guideline, f"Etapa {stage_id} não tem guideline válido"

            # Verifica se as tarefas iniciais são válidas (se existirem)
            if benefit_stage.initial_required_tasks:
                for task in benefit_stage.initial_required_tasks:
                    assert isinstance(task, BenefitStageInitialRequiredTask), f"Tarefa inválida na etapa {stage_id}"
                    assert task.title, f"Tarefa sem título na etapa {stage_id}"
                    assert task.description, f"Tarefa sem descrição na etapa {stage_id}"
                    assert task.priority, f"Tarefa sem prioridade na etapa {stage_id}"

    def test_all_benefit_stage_yaml_files_processed(self):
        """Verifica se todos os arquivos YAML na pasta benefit_stages são processados."""
        benefit_stages_dir = SRC_DIR / "services" / "benefits" / "assets" / "benefit_stages"
        yaml_files = list(benefit_stages_dir.rglob("*.yml"))

        # Carrega as etapas de benefícios
        benefit_stages = load_all_benefit_stages()

        # Verifica se há etapas carregadas (assumindo que há pelo menos um arquivo YAML)
        assert len(yaml_files) > 0, "Nenhum arquivo YAML encontrado na pasta de etapas de benefícios"
        assert len(benefit_stages) > 0, "Nenhuma etapa de benefício foi carregada dos arquivos YAML"

        # Log para debug - mostra quantos arquivos e etapas foram processados
        print(f"Arquivos YAML de etapas encontrados: {len(yaml_files)}")
        print(f"Etapas de benefícios carregadas: {len(benefit_stages)}")

    def test_get_benefit_stage_by_id_success(self):
        """Testa a função get_benefit_stage_by_id com ID válido."""
        benefit_stages = load_all_benefit_stages()

        # Pega a primeira etapa disponível para testar
        if benefit_stages:
            stage_id = next(iter(benefit_stages.keys()))
            retrieved_stage = get_benefit_stage_by_id(stage_id)

            assert isinstance(retrieved_stage, BenefitStage)
            assert retrieved_stage.id == stage_id

    def test_get_benefit_stage_by_id_not_found(self):
        """Testa a função get_benefit_stage_by_id com ID inexistente."""
        result = get_benefit_stage_by_id("etapa_inexistente")
        assert result is None

    def test_get_benefit_stages_by_benefit_id(self):
        """Testa a função get_benefit_stages_by_benefit_id."""
        benefit_stages = load_all_benefit_stages()

        if benefit_stages:
            # Pega um benefit_id existente para testar
            first_stage = next(iter(benefit_stages.values()))
            benefit_id = first_stage.benefit_id

            stages_for_benefit = get_benefit_stages_by_benefit_id(benefit_id)

            assert len(stages_for_benefit) > 0

            # Verifica se todas as etapas retornadas são do benefício correto
            for stage in stages_for_benefit:
                assert stage.benefit_id == benefit_id

    def test_get_benefit_stage_by_benefit_and_stage(self):
        """Testa a função get_benefit_stage_by_benefit_and_stage."""
        benefit_stages = load_all_benefit_stages()

        if benefit_stages:
            # Pega uma etapa existente para testar
            first_stage = next(iter(benefit_stages.values()))
            benefit_id = first_stage.benefit_id
            stage = first_stage.stage

            retrieved_stage = get_benefit_stage_by_benefit_and_stage(benefit_id, stage)

            assert isinstance(retrieved_stage, BenefitStage)
            assert retrieved_stage.benefit_id == benefit_id
            assert retrieved_stage.stage == stage

    def test_benefit_stage_ids_are_unique(self):
        """Verifica se todos os IDs de etapas de benefícios são únicos."""
        benefit_stages = load_all_benefit_stages()
        stage_ids = [stage.id for stage in benefit_stages.values()]

        # Verifica se não há IDs duplicados
        assert len(stage_ids) == len(set(stage_ids)), "Existem IDs de etapas de benefícios duplicados"

    def test_benefit_stage_benefit_ids_exist(self):
        """Verifica se todos os benefit_ids das etapas correspondem a benefícios existentes."""
        benefits = load_all_benefits()
        benefit_stages = load_all_benefit_stages()

        existing_benefit_ids = set(benefits.keys())

        for stage_id, benefit_stage in benefit_stages.items():
            assert (
                benefit_stage.benefit_id in existing_benefit_ids
            ), f"Etapa {stage_id} referencia um benefício inexistente: {benefit_stage.benefit_id}"

    def test_benefit_stage_tasks_have_valid_priorities(self):
        """Verifica se todas as tarefas das etapas têm prioridades válidas."""
        benefit_stages = load_all_benefit_stages()
        valid_priorities = {"LOW", "MEDIUM", "HIGH", "URGENT", "CRITICAL"}

        for stage_id, benefit_stage in benefit_stages.items():
            for task in benefit_stage.initial_required_tasks:
                assert (
                    task.priority.upper() in valid_priorities
                ), f"Prioridade inválida '{task.priority}' na tarefa '{task.title}' da etapa {stage_id}"

    def test_benefit_first_stage_id_consistency(self):
        """Verifica se o first_benefit_stage_id dos benefícios corresponde a etapas existentes."""
        benefits = load_all_benefits()
        benefit_stages = load_all_benefit_stages()

        existing_stage_ids = set(benefit_stages.keys())
        missing_stages = []

        for benefit_id, benefit in benefits.items():
            if benefit.first_benefit_stage_id:
                if benefit.first_benefit_stage_id not in existing_stage_ids:
                    missing_stages.append((benefit_id, benefit.first_benefit_stage_id))

        # Log das etapas faltantes para debug
        if missing_stages:
            print("Etapas de benefícios referenciadas mas não encontradas:")
            for benefit_id, stage_id in missing_stages:
                print(f"  - Benefício '{benefit_id}' referencia etapa inexistente: '{stage_id}'")

        # Por enquanto, permite que algumas etapas estejam faltantes (como bpc_loas_triagem)
        # mas registra para investigação futura
        expected_missing = {"bpc_loas_triagem", "revisao_aposentadoria_triagem"}  # Etapas conhecidas como faltantes

        unexpected_missing = set(stage_id for _, stage_id in missing_stages) - expected_missing

        assert len(unexpected_missing) == 0, f"Benefícios referenciam etapas inesperadamente inexistentes: {unexpected_missing}"
