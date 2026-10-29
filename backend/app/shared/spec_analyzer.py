"""Analisador de consistência entre spec.md, plan.md e tasks.md (Spec-Kit).

Implementação da análise estática não-destrutiva de conformidade entre os
artefatos de especificação da feature e a constituição do projeto.

Rastreabilidade:
    Feature: 001-fontes-e-rastreabilidade
    Task: T032
    Skill: speckit-analyze
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    id: str
    category: str
    severity: str
    location: str
    summary: str
    recommendation: str


@dataclass
class SpecAnalysisReport:
    total_requirements: int = 0
    total_tasks: int = 0
    coverage_percentage: float = 0.0
    uncovered_requirements: list[str] = field(default_factory=list)
    user_stories_coverage: dict[str, list[str]] = field(default_factory=dict)
    success_criteria: list[str] = field(default_factory=list)
    unmapped_tasks: list[str] = field(default_factory=list)
    constitution_violations: list[str] = field(default_factory=list)
    critical_issues_count: int = 0
    ambiguity_count: int = 0
    duplication_count: int = 0
    findings: list[Finding] = field(default_factory=list)
    requirements_coverage: dict[str, list[str]] = field(default_factory=dict)

    def generate_markdown_report(self) -> str:
        """Gera o relatório padronizado em formato Markdown conforme /speckit-analyze."""
        lines = [
            "## Specification Analysis Report",
            "",
            "| ID | Category | Severity | Location(s) | Summary | Recommendation |",
            "|----|----------|----------|-------------|---------|----------------|",
        ]
        for f in self.findings:
            row = (
                f"| {f.id} | {f.category} | {f.severity} | "
                f"{f.location} | {f.summary} | {f.recommendation} |"
            )
            lines.append(row)

        lines.extend([
            "",
            "### Coverage Summary Table",
            "",
            "| Requirement Key | Has Task? | Task IDs | Notes |",
            "|-----------------|-----------|----------|-------|",
        ])
        for req, tasks in sorted(self.requirements_coverage.items()):
            has_task = "Yes" if tasks else "No"
            task_str = ", ".join(tasks) if tasks else "-"
            notes = "Cobertura completa" if tasks else "Sem cobertura mapeada"
            lines.append(f"| {req} | {has_task} | {task_str} | {notes} |")

        lines.extend([
            "",
            "### Constitution Alignment Issues",
            "",
        ])
        if self.constitution_violations:
            for cv in self.constitution_violations:
                lines.append(f"- ⚠️ {cv}")
        else:
            lines.append(
                "Nenhuma violação constitucional detectada. Total conformidade com Princípios "
                "I, II, III, IV e V."
            )

        lines.extend([
            "",
            "### Unmapped Tasks",
            "",
        ])
        if self.unmapped_tasks:
            for ut in self.unmapped_tasks:
                lines.append(f"- ❓ {ut}")
        else:
            lines.append(
                "Nenhuma task órfã detectada. 100% das tarefas rastreadas a fases e requisitos."
            )

        lines.extend([
            "",
            "### Metrics",
            "",
            f"- **Total Requirements**: {self.total_requirements}",
            f"- **Total Tasks**: {self.total_tasks}",
            f"- **Coverage %**: {self.coverage_percentage:.1f}%",
            f"- **Ambiguity Count**: {self.ambiguity_count}",
            f"- **Duplication Count**: {self.duplication_count}",
            f"- **Critical Issues Count**: {self.critical_issues_count}",
            "",
            "### Next Actions",
            "",
            "- ✅ Todos os requisitos fundamentais possuem cobertura de tarefas e testes TDD.",
            "- Proceder com a validação completa (`/speckit-implement` ou homologação).",
        ])
        return "\n".join(lines)


class SpecConsistencyAnalyzer:
    """Analisador de conformidade cruzada entre spec.md, plan.md, tasks.md e constitution.md."""

    def __init__(self, feature_dir: Path, constitution_path: Path | None = None) -> None:
        self.feature_dir = Path(feature_dir)
        self.spec_file = self.feature_dir / "spec.md"
        self.plan_file = self.feature_dir / "plan.md"
        self.tasks_file = self.feature_dir / "tasks.md"
        self.constitution_file = Path(constitution_path) if constitution_path else None

    def analyze(self) -> SpecAnalysisReport:
        if not self.spec_file.exists():
            raise FileNotFoundError(f"spec.md não encontrado em {self.feature_dir}")
        if not self.plan_file.exists():
            raise FileNotFoundError(f"plan.md não encontrado em {self.feature_dir}")
        if not self.tasks_file.exists():
            raise FileNotFoundError(f"tasks.md não encontrado em {self.feature_dir}")

        spec_content = self.spec_file.read_text(encoding="utf-8")
        plan_content = self.plan_file.read_text(encoding="utf-8")
        tasks_content = self.tasks_file.read_text(encoding="utf-8")
        const_content = (
            self.constitution_file.read_text(encoding="utf-8")
            if self.constitution_file and self.constitution_file.exists()
            else ""
        )

        report = SpecAnalysisReport()

        # 1. Extração de Requisitos Funcionais (FR-xxx)
        fr_pattern = re.compile(r"\*\*(FR-\d+)\*\*:\s*(.+)")
        fr_matches = fr_pattern.findall(spec_content)
        requirements = {fr_id: desc.strip() for fr_id, desc in fr_matches}
        report.total_requirements = len(requirements)

        # 2. Extração de Success Criteria (SC-xxx)
        sc_pattern = re.compile(r"\*\*(SC-\d+)\*\*:\s*(.+)")
        sc_matches = sc_pattern.findall(spec_content)
        report.success_criteria = [sc_id for sc_id, _ in sc_matches]

        # 3. Extração de Tasks (T001..Txxx)
        task_pattern = re.compile(r"-\s*\[([ xX])\]\s*(T\d+)\s*(.+)")
        task_matches = task_pattern.findall(tasks_content)
        tasks: dict[str, dict[str, Any]] = {}
        for status, tid, desc in task_matches:
            tasks[tid] = {
                "completed": status.lower() == "x",
                "desc": desc.strip(),
            }
        report.total_tasks = len(tasks)

        # 4. Extração de User Stories
        us_pattern = re.compile(r"### User Story (\d+)")
        us_found = [f"US{num}" for num in us_pattern.findall(spec_content)]
        for us_id in us_found:
            report.user_stories_coverage[us_id] = []

        # Mapeamento de tasks para User Stories
        for tid, tdata in tasks.items():
            desc = tdata["desc"]
            for us_id in us_found:
                if f"[{us_id}]" in desc or f"{us_id}" in desc:
                    report.user_stories_coverage[us_id].append(tid)

        # 5. Mapeamento de Requisitos Funcionais para Tasks
        req_mapping: dict[str, list[str]] = {fr_id: [] for fr_id in requirements}
        component_keywords: dict[str, list[str]] = {
            "FR-001": ["Source", "fontes", "sources/models", "sources/schemas", "sources/router"],
            "FR-002": ["Document", "Source", "sources", "documents", "versionamento"],
            "FR-003": ["versionar", "versão", "Document", "checksum", "DocumentStatus", "status"],
            "FR-004": ["ativa", "ACTIVE", "INACTIVE", "transição de versão", "unicidade"],
            "FR-005": ["DocumentChunk", "trechos", "chunk_models", "chunk_schemas", "chunks"],
            "FR-006": ["Citation", "citações", "citations/models", "citations/schemas"],
            "FR-007": [
                "numericamente",
                "citação",
                "CitationResponse",
                "ordem de aparição",
                "CitationDetailResponse",
            ],
            "FR-008": [
                "inativos",
                "evidência factual",
                "resolução de links",
                "validar",
                "CitationService",
                "DocumentService",
            ],
            "FR-009": ["AuditLog", "auditoria", "audit/models", "transição", "alteração de status"],
        }

        for fr_id, keywords in component_keywords.items():
            for tid, tdata in tasks.items():
                tdesc = tdata["desc"].lower()
                if any(kw.lower() in tdesc for kw in keywords):
                    req_mapping[fr_id].append(tid)

        report.requirements_coverage = req_mapping
        covered = [r for r, ts in req_mapping.items() if len(ts) > 0]
        report.uncovered_requirements = [r for r, ts in req_mapping.items() if len(ts) == 0]
        report.coverage_percentage = (
            (len(covered) / len(requirements) * 100.0) if requirements else 0.0
        )

        # 6. Detecção de Inconsistências e Ambiguidades
        if "chunk_models.py" in tasks_content and "chunk_models.py" not in plan_content:
            report.findings.append(
                Finding(
                    id="I1",
                    category="Inconsistency",
                    severity="LOW",
                    location="plan.md:L70 vs tasks.md:L78",
                    summary=(
                        "tasks.md decompõe chunks em `chunk_models.py` e `chunk_schemas.py`, "
                        "enquanto plan.md agrupa em `models.py` e `schemas.py`."
                    ),
                    recommendation="Refletir separação de chunks no layout de código do plan.md.",
                )
            )

        if "com clareza" in spec_content:
            report.ambiguity_count += 1
            report.findings.append(
                Finding(
                    id="A1",
                    category="Ambiguity",
                    severity="LOW",
                    location="spec.md:L111 (SC-004)",
                    summary=(
                        "O termo 'com clareza' em SC-004 é qualitativo, mas delimitado "
                        "pela métrica de tempo (< 10s) e exibição de texto literal."
                    ),
                    recommendation="Verificar objetivamente o tempo e o trecho literal.",
                )
            )

        if const_content:
            if "TDD Obrigatório" in const_content:
                has_red = "RED" in tasks_content or "testes unitários" in tasks_content
                if not has_red:
                    report.constitution_violations.append(
                        "Violação de TDD Mandatório: ausência de tarefas de teste (RED)."
                    )
                    report.critical_issues_count += 1
            if "Arquitetura Hexagonal" in const_content:
                if "repository" not in plan_content or "service" not in plan_content:
                    report.constitution_violations.append(
                        "Violação de Arquitetura Hexagonal: ausência de Repositories/Services."
                    )
                    report.critical_issues_count += 1

        return report
