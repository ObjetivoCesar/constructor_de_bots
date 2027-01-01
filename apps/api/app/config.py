"""Configuración de servidor. Los secretos llegan por entorno, nunca por el chat."""

from functools import lru_cache
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, Field


PROJECT_ROOT = next(
    (
        parent
        for parent in Path(__file__).resolve().parents
        if (parent / ".agents").is_dir()
    ),
    Path(__file__).resolve().parents[1],
)
DEFAULT_CONTRACTS_DIR = (
    PROJECT_ROOT / ".agents" / "skills" / "bibliotecario-datos" / "contracts"
)
DEFAULT_WIDGET_DIR = PROJECT_ROOT / "apps" / "widget"
DEFAULT_KNOWLEDGE_FILE = (
    PROJECT_ROOT
    / "products"
    / "activaqr"
    / "contacto-digital"
    / "knowledge"
    / "ActivaQR_Expediente_y_FAQ_2026-12-29-v5.md"
)


class Settings(BaseModel):
    """Valores fijados por el adaptador local, nunca por el mensaje del usuario."""

    database_url: str = Field(min_length=1)
    company_code: str = Field(default="activaqr", min_length=1)
    product_code: str = Field(default="contacto-digital", min_length=1)
    input_connection_id: UUID = UUID("33333333-3333-4333-8333-333333333333")
    contracts_dir: Path = DEFAULT_CONTRACTS_DIR
    knowledge_file: Path = DEFAULT_KNOWLEDGE_FILE

    # Texto: DeepSeek es el proveedor principal; Gemini queda para pruebas/respaldo.
    llm_provider: str = "gemini"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = Field(default=45.0, gt=0, le=300)
    deepseek_api_key: str = ""
    gemini_api_keys: tuple[str, ...] = ()

    # Audio: Groq Whisper. El audio se procesa en memoria y no se persiste.
    stt_provider: str = "groq"
    stt_base_url: str = ""
    stt_api_key: str = ""
    stt_model: str = "whisper-large-v3-turbo"
    stt_timeout_seconds: float = Field(default=60.0, gt=0, le=300)
    max_audio_bytes: int = Field(default=25 * 1024 * 1024, gt=0)

    # Handoff WhatsApp -> widget (atribución solo al abrir el enlace).
    handoff_api_token: str = ""
    handoff_signing_secret: str = ""
    handoff_public_base_url: str = "https://activaqr-chat.178.238.238.158.sslip.io"
    handoff_ttl_seconds: int = Field(default=86400, ge=60, le=604800)

    # Persistencia remota de Contacto Digital en ActivaQR (apagada por defecto).
    activaqr_persistence_enabled: bool = False
    activaqr_base_url: str = "https://activaqr.com"
    activaqr_bibliotecario_api_key: str = ""
    activaqr_company_id: UUID | None = None
    activaqr_product_id: UUID | None = None
    activaqr_connection_id: str = ""
    activaqr_provider: str = "whatsapp"
    activaqr_external_prefix: str = "ALL-"
    activaqr_identity_link_enabled: bool = False

    @classmethod
    def from_environment(cls) -> "Settings":
        import os

        knowledge_file = Path(os.environ.get("KNOWLEDGE_FILE", DEFAULT_KNOWLEDGE_FILE))
        # El contenedor local creado con la imagen anterior aún fija la ruta de v4.
        if knowledge_file == Path("/knowledge/ActivaQR_Expediente_y_FAQ_2026-12-26-v4.md"):
            knowledge_file = knowledge_file.with_name(DEFAULT_KNOWLEDGE_FILE.name)

        gemini_keys: list[str] = []
        for name in (
            "GEMINI_API_KEYS",
            "GEMINI_API_KEY",
            "GEMINI_API_KEY_1",
            "GEMINI_API_KEY_2",
            "GEMINI_API_KEY_3",
            "GEMINI_API_KEY_4",
            "GEMINI_API_KEY_5",
            "GEMINI_KEY",
            "GEMINI_KEY_1",
            "GEMINI_KEY_2",
            "GEMINI_KEY_3",
            "GOOGLE_API_KEY",
            "GOOGLE_API_KEY_1",
            "GOOGLE_API_KEY_2",
        ):
            raw = os.environ.get(name, "")
            for value in raw.split(","):
                key = value.strip()
                if key and key not in gemini_keys:
                    gemini_keys.append(key)

        deepseek_api_key = next(
            (
                os.environ.get(name, "").strip()
                for name in (
                    "DEEPSEEK_API_KEY",
                    "DEEPSEEK_API_KEY_1",
                    "DEEPSEEK_KEY",
                    "DEEPSEEK_KEY_1",
                    "DEEPSEEK_API_TOKEN",
                    "DEEPSEEK_TOKEN",
                    "API_DEEPSEEK",
                )
                if os.environ.get(name, "").strip()
            ),
            "",
        )
        groq_api_key = next(
            (
                os.environ.get(name, "").strip()
                for name in (
                    "STT_API_KEY",
                    "GROQ_API_KEY",
                    "GROQ_API_KEY_1",
                    "GROQ_KEY",
                    "GROQ_API_TOKEN",
                )
                if os.environ.get(name, "").strip()
            ),
            "",
        )

        def optional_uuid(name: str) -> UUID | None:
            raw = os.environ.get(name, "").strip()
            return UUID(raw) if raw else None

        bibliotecario_key = next(
            (
                os.environ.get(name, "").strip()
                for name in (
                    "ACTIVAQR_BIBLIOTECARIO_API_KEY",
                    "BIBLIOTECARIO_API_KEY",
                )
                if os.environ.get(name, "").strip()
            ),
            "",
        )

        return cls(
            database_url=os.environ.get("DATABASE_URL", ""),
            company_code=os.environ.get("LOCAL_COMPANY_CODE", "activaqr"),
            product_code=os.environ.get("LOCAL_PRODUCT_CODE", "contacto-digital"),
            input_connection_id=UUID(
                os.environ.get(
                    "LOCAL_INPUT_CONNECTION_ID",
                    "33333333-3333-4333-8333-333333333333",
                )
            ),
            contracts_dir=Path(
                os.environ.get("BIBLIOTECARIO_CONTRACTS_DIR", DEFAULT_CONTRACTS_DIR)
            ),
            knowledge_file=knowledge_file,
            llm_provider=os.environ.get("LLM_PROVIDER", "gemini").strip().lower(),
            llm_base_url=os.environ.get("LLM_BASE_URL", "").strip(),
            llm_api_key=os.environ.get("LLM_API_KEY", "").strip(),
            llm_model=os.environ.get("LLM_MODEL", "").strip(),
            llm_timeout_seconds=float(os.environ.get("LLM_TIMEOUT_SECONDS", "45")),
            deepseek_api_key=deepseek_api_key,
            gemini_api_keys=tuple(gemini_keys),
            stt_provider=os.environ.get("STT_PROVIDER", "groq").strip().lower(),
            stt_base_url=os.environ.get("STT_BASE_URL", "").strip(),
            stt_api_key=groq_api_key,
            stt_model=os.environ.get("STT_MODEL", "whisper-large-v3-turbo").strip(),
            stt_timeout_seconds=float(os.environ.get("STT_TIMEOUT_SECONDS", "60")),
            max_audio_bytes=int(os.environ.get("STT_MAX_AUDIO_MB", "25")) * 1024 * 1024,
            handoff_api_token=os.environ.get("HANDOFF_API_TOKEN", "").strip(),
            handoff_signing_secret=os.environ.get("HANDOFF_SIGNING_SECRET", "").strip(),
            handoff_public_base_url=os.environ.get(
                "HANDOFF_PUBLIC_BASE_URL",
                "https://activaqr-chat.178.238.238.158.sslip.io",
            ).strip().rstrip("/"),
            handoff_ttl_seconds=int(os.environ.get("HANDOFF_TTL_SECONDS", "86400")),
            activaqr_persistence_enabled=os.environ.get(
                "ACTIVAQR_PERSISTENCE_ENABLED", "0"
            ).strip().lower() in {"1", "true", "yes", "on"},
            activaqr_base_url=os.environ.get(
                "ACTIVAQR_BASE_URL", "https://activaqr.com"
            ).strip().rstrip("/"),
            activaqr_bibliotecario_api_key=bibliotecario_key,
            activaqr_company_id=optional_uuid("ACTIVAQR_COMPANY_ID"),
            activaqr_product_id=optional_uuid("ACTIVAQR_PRODUCT_ID"),
            activaqr_connection_id=os.environ.get(
                "ACTIVAQR_CONNECTION_ID", ""
            ).strip(),
            activaqr_provider=os.environ.get(
                "ACTIVAQR_PROVIDER", "whatsapp"
            ).strip().lower() or "whatsapp",
            activaqr_external_prefix=os.environ.get(
                "ACTIVAQR_EXTERNAL_PREFIX", "ALL-"
            ).strip() or "ALL-",
            activaqr_identity_link_enabled=os.environ.get(
                "ACTIVAQR_IDENTITY_LINK_ENABLED", "0"
            ).strip().lower() in {"1", "true", "yes", "on"},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_environment()