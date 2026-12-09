from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # radice del repo


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # Provider OpenAI: se OPENAI_API_KEY c'è, chat ed embedding passano da OpenAI e le OPENROUTER_* sono ignorate.
    # OpenAI non ha embedding di immagini né reranker: le immagini si embeddano dal testo (alt + contesto)
    # e la pertinenza è il coseno (soglie OPENAI_* in retrieve.py).
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_llm_model: str = "gpt-4.1-mini"
    openai_embed_model: str = "text-embedding-3-large"  # accorciato a EMBED_DIM con il parametro `dimensions`
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "deepseek/deepseek-v4-flash"
    embed_model: str = "voyageai/voyage-multimodal-3.5"
    embed_dim: int = 1024
    # reranker: dà un punteggio di pertinenza calibrato, usato anche per decidere quando dire "non sono sicuro"
    rerank_model: str = "voyageai/rerank-2.5"
    # secondo passaggio LLM che controlla ogni card contro le fonti citate (più lento di ~2-4 s, molto più affidabile)
    verify_answers: bool = True
    database_url: str = "postgresql://greenathon:greenathon@localhost:5432/greenathon"
    osm_user_agent: str = "greenathon-camerino-prototype/0.1 (contatto: METTI_EMAIL)"
    camerino_viewbox: str = "13.02,43.17,13.11,43.10"  # lon_min,lat_max,lon_max,lat_min
    images_dir: str = "backend/data/images"
    # fallback immagini da Wikimedia Commons (licenza libera, ma NON sono pagine verificate dall'admin): spento di default
    allow_commons_images: bool = False

    @property
    def use_openai(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def api_key(self) -> str:
        return self.openai_api_key or self.openrouter_api_key

    @property
    def base_url(self) -> str:
        return self.openai_base_url if self.use_openai else self.openrouter_base_url

    @property
    def chat_model(self) -> str:
        return self.openai_llm_model if self.use_openai else self.llm_model

    @property
    def embedding_model(self) -> str:
        return self.openai_embed_model if self.use_openai else self.embed_model

    @property
    def images_path(self) -> Path:
        """IMAGES_DIR assoluto (relativo alla radice del repo se non è già assoluto)."""
        p = Path(self.images_dir)
        return p if p.is_absolute() else ROOT / p


settings = Settings()
