from datetime import date
from typing import List, Literal, Dict, Any

from pydantic import BaseModel, Field

from PyNast.ResponseAdapter.models.views.base import DisplaySection

# --- Domain Models ---

class ProjectSummarySchema(BaseModel):
    project_name: str
    overall_status: Literal["On Track", "At Risk", "Delayed"]

class KpiSetSchema(BaseModel):
    budget_burn_percentage: float
    schedule_slip_days: int

class CommitActivitySchema(BaseModel):
    dates: List[date]
    commit_counts: List[int]

class IssueBlockerSchema(BaseModel):
    issue_id: str
    title: str
    priority: Literal["High", "Medium", "Low"]

# --- View Model ---

class ProjectHealthWidget(DisplaySection):
    view_type: Literal["project_health_widget"] = "project_health_widget"

    # Fields that will hold the instantiated domain models
    summary: ProjectSummarySchema
    kpis: KpiSetSchema
    activity_chart: CommitActivitySchema
    blockers: List[IssueBlockerSchema]


project_health_dashboard_profile = {
  "ProjectHealthDashboardProfile": {
    "profile_name": "ProjectHealthDashboardProfile",
    "version": "3.0",
    "client_sections_order": [
      "project_health"
    ],
    "section_configs": {
      "project_health": {
        "section_name": "project_health",
        "view": {
          "view_type": "project_health_widget",
          "field_mapping": {
            "summary": "project_summary_provider",
            "kpis": "kpi_provider",
            "activity_chart": "commit_provider",
            "blockers": "blocker_provider"
          },
          "metadata": {}
        },
        "data_providers": {
          "project_summary_provider": {
            "data_source": {
              "source": "response",
              "path": "self.payload.project_summary"
            },
            "resolver": {
              "resolver_name": "ResponseResolver",
              "resolver_mode": "sync",
              "resolver_kwargs": {}
            },
            "transformer_pipeline": [],
            "schema_config": {
              "schema_name": "ProjectSummarySchema",
              "expects": "dict",
              "data_mapping": "__root__",
              "is_list": False,
              "processor_name": "default_schema_processor",
              "static_fields": {}
            }
          },
          "kpi_provider": {
            "data_source": {
              "source": "response",
              "path": "self.payload.kpi_data"
            },
            "resolver": {
              "resolver_name": "ResponseResolver",
              "resolver_mode": "sync",
              "resolver_kwargs": {}
            },
            "transformer_pipeline": [],
            "schema_config": {
              "schema_name": "KpiSetSchema",
              "expects": "dict",
              "data_mapping": "__root__",
              "is_list": False,
              "processor_name": "default_schema_processor",
              "static_fields": {}
            }
          },
          "commit_provider": {
            "data_source": {
              "source": "response",
              "path": "self.payload.git_history"
            },
            "resolver": {
              "resolver_name": "ResponseResolver",
              "resolver_mode": "sync",
              "resolver_kwargs": {}
            },
            "transformer_pipeline": [],
            "schema_config": {
              "schema_name": "CommitActivitySchema",
              "expects": "dict.chartjs",
              "data_mapping": "__root__",
              "is_list": False,
              "processor_name": "default_schema_processor",
              "static_fields": {}
            }
          },
          "blocker_provider": {
            "data_source": {
              "source": "response",
              "path": "self.payload.issues"
            },
            "resolver": {
              "resolver_name": "ResponseResolver",
              "resolver_mode": "sync",
              "resolver_kwargs": {}
            },
            "transformer_pipeline": [
              {
                "transformer_name": "filter_high_priority",
                "consumes": "list.dicts",
                "produces": "list.dicts",
                "transformer_kwargs": {}
              }
            ],
            "schema_config": {
              "schema_name": "IssueBlockerSchema",
              "expects": "list.dicts",
              "data_mapping": "__root__",
              "is_list": True,
              "processor_name": "default_schema_processor",
              "static_fields": {}
            }
          }
        }
      }
    }
  }
}