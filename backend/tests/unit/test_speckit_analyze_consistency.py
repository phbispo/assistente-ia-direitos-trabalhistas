"""T032: Teste automatizado de consistência entre spec, plan e tasks (RED -> GREEN).

Rastreabilidade:
    Feature: 001-fontes-e-rastreabilidade
    Task: T032
    Milestone: v0.1.0 - MVP Rastreabilidade Documental
"""

from pathlib import Path

import pytest

from app.shared.spec_analyzer import SpecConsistencyAnalyzer

pytestmark = pytest.mark.unit


@pytest.fixture(scope="session", autouse=True)
def _schema() -> None:
    """Substitui no escopo deste módulo a fixture global que requer PostgreSQL."""


@pytest.fixture
def repo_root() -> Path:
    # backend/tests/unit -> repo_root = ../../..
    return Path(__file__).resolve().parent.parent.parent.parent


@pytest.fixture
def feature_dir(repo_root: Path) -> Path:
    return repo_root / "specs" / "001-fontes-e-rastreabilidade"


@pytest.fixture
def analyzer(feature_dir: Path, repo_root: Path) -> SpecConsistencyAnalyzer:
    constitution_path = repo_root / ".specify" / "memory" / "constitution.md"
    return SpecConsistencyAnalyzer(feature_dir=feature_dir, constitution_path=constitution_path)


class TestSpecConsistencyAnalyzer:
    def test_todos_os_requisitos_funcionais_tem_cobertura_de_tasks(
        self, analyzer: SpecConsistencyAnalyzer
    ) -> None:
        """Garante que todos os requisitos funcionais FR-001 a FR-009 possuem tasks associadas."""
        report = analyzer.analyze()
        assert report.total_requirements >= 9
        assert report.coverage_percentage == 100.0
        assert len(report.uncovered_requirements) == 0

    def test_todas_as_historias_de_usuario_possuem_tasks_tdd(
        self, analyzer: SpecConsistencyAnalyzer
    ) -> None:
        """Garante que as User Stories (US1, US2, US3) possuem tasks de teste e implementação."""
        report = analyzer.analyze()
        stories = report.user_stories_coverage
        assert "US1" in stories and len(stories["US1"]) > 0
        assert "US2" in stories and len(stories["US2"]) > 0
        assert "US3" in stories and len(stories["US3"]) > 0

    def test_criterios_de_sucesso_mensuraveis_rastreados(
        self, analyzer: SpecConsistencyAnalyzer
    ) -> None:
        """Garante que os Success Criteria (SC-001 a SC-004) estão mapeados no plano e tasks."""
        report = analyzer.analyze()
        assert len(report.success_criteria) >= 4
        for sc_id in ["SC-001", "SC-002", "SC-003", "SC-004"]:
            assert sc_id in report.success_criteria

    def test_alinhamento_com_principios_da_constituicao(
        self, analyzer: SpecConsistencyAnalyzer
    ) -> None:
        """Garante conformidade com os princípios da constituição (TDD, Monólito, Groundedness)."""
        report = analyzer.analyze()
        assert report.critical_issues_count == 0
        assert report.constitution_violations == []

    def test_sem_tasks_orfas_ou_desalinhadas(
        self, analyzer: SpecConsistencyAnalyzer
    ) -> None:
        """Garante que todas as tasks pertencem a fases válidas e possuem rastreabilidade."""
        report = analyzer.analyze()
        assert len(report.unmapped_tasks) == 0
        assert report.total_tasks >= 32
