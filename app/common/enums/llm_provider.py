from enum import StrEnum


class LLMProvider(StrEnum):
    """Known LLM backends. Each value maps to a builder in `app.llm.factory`."""

    MLX = "mlx"
    OPENAI = "openai"
