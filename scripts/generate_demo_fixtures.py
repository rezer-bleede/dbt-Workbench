#!/usr/bin/env python3
"""Generate read-only demo fixtures from sample_artifacts using the real backend services.

Run from the repo root: python3 scripts/generate_demo_fixtures.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.schemas import dbt as dbt_schemas  # noqa: E402
from app.schemas.responses import ArtifactSummary, ModelDetail, ModelSummary, SeedWarningStatus  # noqa: E402
from app.services.artifact_service import ArtifactService  # noqa: E402
from app.services.lineage_service import LineageService  # noqa: E402

ARTIFACTS = ROOT / "sample_artifacts"
OUTPUT = ROOT / "frontend" / "src" / "demo" / "fixtures.json"
STATS_OUTPUT = ROOT / "website" / "src" / "data" / "sampleProject.ts"


def dump(model, value):
    return json.loads(model.model_validate(value).model_dump_json(by_alias=True))


def main():
    artifact_service = ArtifactService(str(ARTIFACTS))
    settings = Settings(dbt_artifacts_path=str(ARTIFACTS))
    lineage = LineageService(artifact_service, settings)

    manifest = artifact_service.get_manifest()
    models = [dump(ModelSummary, m) for m in artifact_service.list_models()]
    graph = lineage.build_model_graph()
    column_graph = lineage.build_column_graph()

    fixtures = {
        "GET /config": {
            "auth": {"enabled": False, "single_project_mode": True},
            "lineage": {
                "default_grouping_mode": settings.default_grouping_mode,
                "max_initial_depth": settings.max_initial_lineage_depth,
                "load_column_lineage_by_default": False,
                "performance_mode": settings.lineage_performance_mode,
            },
            "row_lineage": {
                "enabled": False,
                "mapping_relative_path": settings.row_lineage_mapping_relative_path,
                "max_hops": settings.row_lineage_max_hops,
                "scan_max_rows": settings.row_lineage_scan_max_rows,
            },
            "artifacts_path": str(ARTIFACTS),
        },
        "GET /workspaces": [
            {
                "id": 0,
                "key": "sample",
                "name": "Sample dbt project",
                "description": "Read-only demo built from sample_artifacts",
                "artifacts_path": str(ARTIFACTS),
            }
        ],
        "GET /workspaces/active": {
            "id": 0,
            "key": "sample",
            "name": "Sample dbt project",
            "description": "Read-only demo built from sample_artifacts",
            "artifacts_path": str(ARTIFACTS),
        },
        "GET /health": {"status": "ok", "backend": "dbt-workbench", "version": "demo"},
        "GET /artifacts": dump(ArtifactSummary, artifact_service.get_artifact_summary()),
        "GET /artifacts/seed-status": dump(
            SeedWarningStatus, artifact_service.get_seed_warning_status()
        ),
        "GET /artifacts/versions": {
            "manifest.json": {"current_version": 1},
            "run_results.json": {"current_version": 1},
            "catalog.json": {"current_version": 1},
        },
        "GET /artifacts/versions/check": {
            "updates_available": {
                "manifest.json": False,
                "run_results.json": False,
                "catalog.json": False,
            },
            "any_updates": False,
            "current_versions": {
                "manifest.json": 1,
                "run_results.json": 1,
                "catalog.json": 1,
            },
        },
        "GET /models": models,
        "GET /git/repository": None,
        "GET /execution/runs": {
            "runs": [],
            "total_count": 0,
            "page": 1,
            "page_size": 20,
        },
        "GET /ai/settings": {
            "enabled": False,
            "default_mode": "direct",
            "default_direct_provider": "openai",
            "allow_session_provider_override": False,
            "allow_data_context_results": False,
            "allow_data_context_run_logs": False,
            "ai_system_enabled": False,
            "available_direct_providers": [],
            "has_direct_credentials": {},
        },
        "GET /ai/mcp/servers": [],
        "GET /ai/conversations": [],
        "GET /schedules/environments": [],
        "GET /row-lineage/status": {"enabled": False, "reason": "Not available in demo"},
        "GET /row-lineage/models": {"models": []},
        "GET /lineage/graph": graph.model_dump(mode="json", by_alias=True),
        "GET /lineage/columns": column_graph.model_dump(mode="json", by_alias=True),
        "GET /lineage/columns/evolution": dbt_schemas.ColumnEvolutionResponse(
            available=False,
            message="Demo contains a single manifest version; evolution needs two.",
        ).model_dump(mode="json", by_alias=True),
        "GET /lineage/groups": [
            group.model_dump(mode="json", by_alias=True) for group in lineage.get_grouping_metadata()
        ],
    }

    for model in models:
        model_id = model["unique_id"]
        detail = artifact_service.get_model_detail(model_id)
        if detail:
            fixtures[f"GET /models/{model_id}"] = dump(ModelDetail, detail)
        fixtures[f"GET /lineage/model/{model_id}"] = lineage.get_model_lineage(
            model_id
        ).model_dump(mode="json", by_alias=True)
        fixtures[f"GET /lineage/upstream/{model_id}"] = dump(
            dbt_schemas.ImpactResponse, lineage.get_model_impact(model_id).impact
        )
        fixtures[f"GET /lineage/downstream/{model_id}"] = fixtures[
            f"GET /lineage/upstream/{model_id}"
        ]

    for node in column_graph.nodes:
        column_id = f"{node.model_id}.{node.column}"
        fixtures[f"GET /lineage/upstream/{node.model_id}?column={node.column}"] = dump(
            dbt_schemas.ImpactResponse, lineage.get_column_impact(column_id).impact
        )
        fixtures[f"GET /lineage/downstream/{node.model_id}?column={node.column}"] = (
            fixtures[f"GET /lineage/upstream/{node.model_id}?column={node.column}"]
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(fixtures, indent=2, sort_keys=True) + "\n")

    models_count = len(models)
    edges_count = len(graph.edges)
    run_results = artifact_service.get_run_results() or {}
    results = run_results.get("results", [])
    summary = {
        "project": manifest.get("metadata", {}).get("project_name", "sample"),
        "models": models_count,
        "modelEdges": edges_count,
        "columns": len(column_graph.nodes),
        "artifacts": artifact_service.get_artifact_summary(),
        "runs": {
            "total": len(results),
            "succeeded": sum(r.get("status") == "success" for r in results),
            "failed": sum(r.get("status") == "error" for r in results),
        },
    }
    STATS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    STATS_OUTPUT.write_text(
        "/** Generated by scripts/generate_demo_fixtures.py — do not edit by hand. */\n"
        "export const sampleProject = "
        + json.dumps(summary, indent=2)
        + " as const;\n"
    )
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({len(fixtures)} fixtures) and {STATS_OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
