from functools import lru_cache
from typing import List
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
        extra="ignore",
    )

    # Database settings
    postgres_user: str = Field("user", alias="POSTGRES_USER")
    postgres_password: str = Field("password", alias="POSTGRES_PASSWORD")
    postgres_host: str = Field("localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(5433, alias="POSTGRES_PORT")
    postgres_db: str = Field("dbt_workbench", alias="POSTGRES_DB")

    database_url_override: str | None = Field(None, alias="DATABASE_URL")

    @computed_field
    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override
        return (
            f"postgresql://"
            f"{self.postgres_user}:{self.postgres_password}@"
            f"{self.postgres_host}:{self.postgres_port}/"
            f"{self.postgres_db}"
        )

    # Core application settings
    backend_port: int = Field(8080, alias="BACKEND_PORT")
    dbt_artifacts_path: str = Field("./data/artifacts", alias="DBT_ARTIFACTS_PATH")
    dbt_profiles_path: str = Field("./data/profiles", alias="DBT_PROFILES_PATH")
    backend_version: str = "0.1.0"

    # Authentication and RBAC
    auth_enabled: bool = Field(False, alias="AUTH_ENABLED")
    single_project_mode: bool = Field(False, alias="SINGLE_PROJECT_MODE")

    jwt_secret_key: str = Field("change_me", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field("HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_minutes: int = Field(60 * 24 * 30, alias="REFRESH_TOKEN_EXPIRE_MINUTES")

    password_min_length: int = Field(12, alias="PASSWORD_MIN_LENGTH")
    password_require_uppercase: bool = Field(True, alias="PASSWORD_REQUIRE_UPPERCASE")
    password_require_lowercase: bool = Field(True, alias="PASSWORD_REQUIRE_LOWERCASE")
    password_require_number: bool = Field(True, alias="PASSWORD_REQUIRE_NUMBER")
    password_require_special: bool = Field(False, alias="PASSWORD_REQUIRE_SPECIAL")

    # Headless agent access. When AGENT_API_KEY is set, an API key principal is
    # seeded at startup so agents can authenticate without a human admin.
    agent_api_key: str | None = Field(default=None, alias="AGENT_API_KEY")
    agent_api_key_name: str = Field("agent", alias="AGENT_API_KEY_NAME")
    agent_api_key_role: str = Field("developer", alias="AGENT_API_KEY_ROLE")
    agent_api_key_workspace_ids: List[int] = Field(
        default_factory=list,
        alias="AGENT_API_KEY_WORKSPACE_IDS",
    )

    default_workspace_key: str = Field("default", alias="DEFAULT_WORKSPACE_KEY")
    default_workspace_name: str = Field("Default dbt Project", alias="DEFAULT_WORKSPACE_NAME")
    default_workspace_description: str = Field(
        "Default workspace",
        alias="DEFAULT_WORKSPACE_DESCRIPTION",
    )

    # Live metadata update settings
    artifact_polling_interval: int = Field(5, alias="ARTIFACT_POLLING_INTERVAL")  # seconds
    max_artifact_versions: int = Field(10, alias="MAX_ARTIFACT_VERSIONS")
    monitored_artifact_files: List[str] = Field(
        default=["manifest.json", "run_results.json", "catalog.json"],
        alias="MONITORED_ARTIFACT_FILES",
    )

    # Lineage configuration
    default_grouping_mode: str = Field("none", alias="DEFAULT_GROUPING_MODE")
    max_initial_lineage_depth: int = Field(4, alias="MAX_INITIAL_LINEAGE_DEPTH")
    load_column_lineage_by_default: bool = Field(False, alias="LOAD_COLUMN_LINEAGE_BY_DEFAULT")
    lineage_performance_mode: str = Field("balanced", alias="LINEAGE_PERFORMANCE_MODE")

    # Row lineage configuration
    row_lineage_enabled: bool = Field(True, alias="ROW_LINEAGE_ENABLED")
    row_lineage_mapping_relative_path: str = Field(
        "lineage/lineage.jsonl",
        alias="ROW_LINEAGE_MAPPING_RELATIVE_PATH",
    )
    row_lineage_max_hops: int = Field(6, alias="ROW_LINEAGE_MAX_HOPS")
    row_lineage_scan_max_rows: int = Field(50000, alias="ROW_LINEAGE_SCAN_MAX_ROWS")

    # dbt execution settings
    dbt_project_path: str = Field("./data/repos/default", alias="DBT_PROJECT_PATH")
    git_repos_base_path: str = Field("./data/repos", alias="GIT_REPOS_BASE_PATH")
    max_concurrent_runs: int = Field(1, alias="MAX_CONCURRENT_RUNS")
    max_run_history: int = Field(100, alias="MAX_RUN_HISTORY")
    max_artifact_sets: int = Field(50, alias="MAX_ARTIFACT_SETS")
    log_buffer_size: int = Field(1000, alias="LOG_BUFFER_SIZE")  # lines

    # Catalog settings
    allow_metadata_edits: bool = Field(True, alias="ALLOW_METADATA_EDITS")
    search_indexing_frequency_seconds: int = Field(30, alias="SEARCH_INDEXING_FREQUENCY_SECONDS")
    freshness_threshold_override_minutes: int | None = Field(
        None,
        alias="FRESHNESS_THRESHOLD_OVERRIDE_MINUTES",
    )
    validation_severity: str = Field("warning", alias="VALIDATION_SEVERITY")
    statistics_refresh_policy: str = Field("on_artifact_change", alias="STATISTICS_REFRESH_POLICY")

    # Scheduler settings
    scheduler_enabled: bool = Field(True, alias="SCHEDULER_ENABLED")
    scheduler_poll_interval_seconds: int = Field(30, alias="SCHEDULER_POLL_INTERVAL_SECONDS")
    scheduler_max_catchup_runs: int = Field(10, alias="SCHEDULER_MAX_CATCHUP_RUNS")
    scheduler_default_timezone: str = Field("UTC", alias="SCHEDULER_DEFAULT_TIMEZONE")

    # SQL workspace settings
    sql_workspace_default_connection_url: str | None = Field(
        default=None,
        alias="SQL_WORKSPACE_DEFAULT_CONNECTION_URL",
    )
    sql_workspace_max_rows: int = Field(5000, alias="SQL_WORKSPACE_MAX_ROWS")
    sql_workspace_timeout_seconds: int = Field(60, alias="SQL_WORKSPACE_TIMEOUT_SECONDS")
    sql_workspace_allow_destructive_default: bool = Field(
        False,
        alias="SQL_WORKSPACE_ALLOW_DESTRUCTIVE_DEFAULT",
    )

    # Notification settings
    notifications_slack_timeout_seconds: int = Field(
        10,
        alias="NOTIFICATIONS_SLACK_TIMEOUT_SECONDS",
    )
    notifications_webhook_timeout_seconds: int = Field(
        10,
        alias="NOTIFICATIONS_WEBHOOK_TIMEOUT_SECONDS",
    )
    notifications_email_from: str = Field(
        "dbt-workbench@example.com",
        alias="NOTIFICATIONS_EMAIL_FROM",
    )
    notifications_email_smtp_host: str = Field(
        "localhost",
        alias="NOTIFICATIONS_EMAIL_SMTP_HOST",
    )
    notifications_email_smtp_port: int = Field(25, alias="NOTIFICATIONS_EMAIL_SMTP_PORT")
    notifications_email_use_tls: bool = Field(False, alias="NOTIFICATIONS_EMAIL_USE_TLS")
    notifications_email_username: str = Field(
        "",
        alias="NOTIFICATIONS_EMAIL_USERNAME",
    )
    notifications_email_password: str = Field("", alias="NOTIFICATIONS_EMAIL_PASSWORD")

    # Plugin system settings
    plugin_system_enabled: bool = Field(True, alias="PLUGIN_SYSTEM_ENABLED")
    plugins_directory: str = Field("./plugins", alias="PLUGINS_DIRECTORY")
    plugin_hot_reload_enabled: bool = Field(True, alias="PLUGIN_HOT_RELOAD_ENABLED")
    plugin_api_version: str = Field("1.0.0", alias="PLUGIN_API_VERSION")
    plugin_allowed_env_prefixes: List[str] = Field(
        default=["DBT_", "DBT_WORKBENCH_"],
        alias="PLUGIN_ALLOWED_ENV_PREFIXES",
    )

    # AI settings
    ai_enabled: bool = Field(True, alias="AI_ENABLED")
    ai_secrets_master_key: str | None = Field(default=None, alias="AI_SECRETS_MASTER_KEY")
    ai_default_mode: str = Field("direct", alias="AI_DEFAULT_MODE")
    ai_default_direct_provider: str = Field("openai", alias="AI_DEFAULT_DIRECT_PROVIDER")
    ai_default_direct_model_openai: str | None = Field(
        default=None,
        alias="AI_DEFAULT_DIRECT_MODEL_OPENAI",
    )
    ai_default_direct_model_anthropic: str | None = Field(
        default=None,
        alias="AI_DEFAULT_DIRECT_MODEL_ANTHROPIC",
    )
    ai_default_direct_model_gemini: str | None = Field(
        default=None,
        alias="AI_DEFAULT_DIRECT_MODEL_GEMINI",
    )
    ai_default_direct_model_deeprelay: str | None = Field(
        default=None,
        alias="AI_DEFAULT_DIRECT_MODEL_DEEPRELAY",
    )
    ai_deeprelay_base_url: str | None = Field(default=None, alias="AI_DEEPRELAY_BASE_URL")
    # Shared LLM contract (see .env.example). Workbench-specific AI_* values win.
    llm_api_base_url: str | None = Field(default=None, alias="LLM_API_BASE_URL")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    llm_model: str | None = Field(default=None, alias="LLM_MODEL")
    llm_timeout_seconds: int = Field(60, alias="LLM_TIMEOUT_SECONDS")
    llm_max_tokens: int = Field(4096, alias="LLM_MAX_TOKENS")
    ai_agent_autonomy: str = Field("auto_safe", alias="AI_AGENT_AUTONOMY")
    ai_allow_session_provider_override: bool = Field(
        default=True,
        alias="AI_ALLOW_SESSION_PROVIDER_OVERRIDE",
    )
    ai_mcp_local_allowlist_json: str = Field("{}", alias="AI_MCP_LOCAL_ALLOWLIST_JSON")
    ai_mcp_process_idle_ttl_seconds: int = Field(300, alias="AI_MCP_PROCESS_IDLE_TTL_SECONDS")
    ai_mcp_connect_timeout_seconds: int = Field(20, alias="AI_MCP_CONNECT_TIMEOUT_SECONDS")
    ai_mcp_tool_timeout_seconds: int = Field(120, alias="AI_MCP_TOOL_TIMEOUT_SECONDS")
    ai_max_input_tokens: int | None = Field(default=None, alias="AI_MAX_INPUT_TOKENS")
    ai_max_output_tokens: int | None = Field(default=None, alias="AI_MAX_OUTPUT_TOKENS")
    ai_audit_retention_days: int | None = Field(default=None, alias="AI_AUDIT_RETENTION_DAYS")


@lru_cache
def get_settings() -> Settings:
    return Settings()
