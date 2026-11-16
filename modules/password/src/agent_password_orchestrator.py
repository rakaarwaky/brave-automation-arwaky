"""Password Domain Orchestrator Agent.

Orchestration only: dispatches the single password aggregate entry point to the
injected exporter, importer, lister, and resetter capability protocols.
"""

from __future__ import annotations

from modules.shared.src.common.taxonomy_common_error import (
    BraveAutomationError,
    ConfigurationError,
)
from modules.shared.src.common.taxonomy_common_vo import (
    PasswordRequest,
    PasswordResponse,
)
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.password.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.password.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
    IPasswordListerProtocol,
    IPasswordResetterProtocol,
)


class PasswordOrchestrator(IPasswordAggregate):
    """Orchestrator coordinating password exports, credential queries, and resets."""

    def __init__(
        self,
        exporter: IPasswordExporterProtocol,
        importer: IPasswordImporterProtocol,
        lister: IPasswordListerProtocol,
        resetter: IPasswordResetterProtocol,
    ) -> None:
        self._exporter = exporter
        self._importer = importer
        self._lister = lister
        self._resetter = resetter

    # ─── Block 2: Module Contract ──────────────────────────
    def execute(self, request: PasswordRequest) -> PasswordResponse:
        """Single entry point: dispatch the requested password operation to its capability."""
        try:
            if request.op == "export_passwords":
                payload = self._exporter.export_password_csvs(
                    csv_path=request.csv_path,
                    output_all_dir=request.output_all_dir,
                    output_file=request.output_file,
                )
                return PasswordResponse(op="export_passwords", ok=True, payload=payload)
            if request.op == "list_credentials":
                payload = self._lister.list_credentials(
                    csv_path=request.csv_path,
                    environ=request.environ,
                )
                return PasswordResponse(op="list_credentials", ok=True, payload=payload)
            if request.op == "import_password_csv":
                if not request.csv_path:
                    raise ConfigurationError(
                        "CSV path is required for password import."
                    )
                payload = self._importer.import_password_csv(
                    csv_path=request.csv_path,
                    sync_profiles=request.sync_profiles,
                    user_data_dir=request.user_data_dir,
                )
                return PasswordResponse(
                    op="import_password_csv", ok=True, payload=payload
                )
            if request.op == "reset_passwords":
                payload = self._resetter.reset_all_passwords(
                    user_data_dir=request.user_data_dir
                )
                return PasswordResponse(op="reset_passwords", ok=True, payload=payload)
        except (
            BraveAutomationError,
            ConfigurationError,
            OSError,
            TimeoutError,
            ValueError,
            KeyError,
        ) as exc:
            logger.error(
                "Password aggregate operation failed", op=request.op, error=str(exc)
            )
            return PasswordResponse(
                op=request.op, ok=False, payload=None, error=str(exc)
            )
        return PasswordResponse(
            op=request.op,
            ok=False,
            payload=None,
            error=f"Unsupported operation {request.op}",
        )

    # ─── Block 3: Module Helpers ──────────────────────────
    def _safe_failure_message(self, exc: Exception) -> str:
        """Avoid leaking potentially sensitive exception details to callers."""
        return f"{type(exc).__name__}: {exc}"

    def __repr__(self) -> str:
        return "PasswordOrchestrator()"
