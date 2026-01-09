"""Configuration loader for Memory Jar application."""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class RetrievalParameters(BaseModel):
    """Retrieval algorithm parameters."""

    k_neighbors: int = 50
    surface_count: int = 5
    depth_threshold: float = 0.3
    deep_dive_threshold: float = 0.7
    edge_boost_weights: Dict[str, float] = Field(default_factory=dict)
    diversity_enabled: bool = True
    diversity_threshold: float = 0.8
    min_diverse_memories: int = 2
    probabilistic_sampling: bool = True
    temperature: float = 0.7
    query_timeout_ms: int = 100
    cache_enabled: bool = True
    cache_ttl_seconds: int = 30


class DepthWeights(BaseModel):
    """Depth calculation weights and parameters."""

    weights: Dict[str, float] = Field(default_factory=dict)
    distance_normalization: Dict[str, Any] = Field(default_factory=dict)
    local_density: Dict[str, Any] = Field(default_factory=dict)
    time_decay: Dict[str, Any] = Field(default_factory=dict)
    pin_weights: Dict[str, float] = Field(default_factory=dict)
    normalization: Dict[str, Any] = Field(default_factory=dict)


class NLPConfig(BaseModel):
    """NLP processing configuration."""

    models: Dict[str, str] = Field(default_factory=dict)
    preprocessing: Dict[str, Any] = Field(default_factory=dict)
    keyword_extraction: Dict[str, Any] = Field(default_factory=dict)
    entity_extraction: Dict[str, Any] = Field(default_factory=dict)
    embeddings: Dict[str, Any] = Field(default_factory=dict)
    sentiment: Dict[str, Any] = Field(default_factory=dict)
    topic_modeling: Dict[str, Any] = Field(default_factory=dict)
    async_processing: Dict[str, Any] = Field(default_factory=dict)
    performance: Dict[str, Any] = Field(default_factory=dict)
    error_handling: Dict[str, Any] = Field(default_factory=dict)


class VisualizationConfig(BaseModel):
    """Visualization configuration."""

    umap: Dict[str, Any] = Field(default_factory=dict)
    rendering: Dict[str, Any] = Field(default_factory=dict)
    user_position: Dict[str, Any] = Field(default_factory=dict)
    performance: Dict[str, Any] = Field(default_factory=dict)


class AppSettings(BaseSettings):
    """Application settings from environment variables."""

    database_url: str = Field(
        default="postgresql://memory_jar_user:memory_jar_password@localhost:5432/memory_jar",
        alias="DATABASE_URL"
    )
    faiss_index_path: str = Field(
        default="/app/data/faiss_index",
        alias="FAISS_INDEX_PATH"
    )
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")

    class Config:
        env_file = ".env"
        case_sensitive = False


class ConfigLoader:
    """Loads and manages all configuration files."""

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize the config loader.

        Args:
            config_dir: Path to configuration directory. Defaults to project root/config
        """
        if config_dir is None:
            # Default to project root/config
            project_root = Path(__file__).parent.parent.parent
            self.config_dir = project_root / "config"
        else:
            self.config_dir = Path(config_dir)

        # Load all configurations
        self.retrieval_params = self._load_retrieval_parameters()
        self.depth_weights = self._load_depth_weights()
        self.nlp_config = self._load_nlp_config()
        self.visualization_config = self._load_visualization_config()
        self.app_settings = AppSettings()

    def _load_yaml(self, filename: str) -> Dict[str, Any]:
        """Load a YAML configuration file.

        Args:
            filename: Name of the YAML file to load

        Returns:
            Dictionary containing the configuration

        Raises:
            FileNotFoundError: If the configuration file doesn't exist
        """
        filepath = self.config_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Configuration file not found: {filepath}")

        with open(filepath, 'r') as f:
            return yaml.safe_load(f)

    def _load_retrieval_parameters(self) -> RetrievalParameters:
        """Load retrieval parameters from YAML."""
        try:
            data = self._load_yaml("retrieval_parameters.yaml")
            return RetrievalParameters(**data)
        except Exception as e:
            print(f"Warning: Failed to load retrieval parameters: {e}")
            return RetrievalParameters()

    def _load_depth_weights(self) -> DepthWeights:
        """Load depth weights from YAML."""
        try:
            data = self._load_yaml("depth_weights.yaml")
            return DepthWeights(**data)
        except Exception as e:
            print(f"Warning: Failed to load depth weights: {e}")
            return DepthWeights()

    def _load_nlp_config(self) -> NLPConfig:
        """Load NLP configuration from YAML."""
        try:
            data = self._load_yaml("nlp_config.yaml")
            return NLPConfig(**data)
        except Exception as e:
            print(f"Warning: Failed to load NLP config: {e}")
            return NLPConfig()

    def _load_visualization_config(self) -> VisualizationConfig:
        """Load visualization configuration from YAML."""
        try:
            data = self._load_yaml("visualization_config.yaml")
            return VisualizationConfig(**data)
        except Exception as e:
            print(f"Warning: Failed to load visualization config: {e}")
            return VisualizationConfig()

    def save_retrieval_parameters(self, params: RetrievalParameters) -> None:
        """Save retrieval parameters to YAML.

        Args:
            params: RetrievalParameters object to save
        """
        filepath = self.config_dir / "retrieval_parameters.yaml"
        with open(filepath, 'w') as f:
            yaml.dump(params.model_dump(), f, default_flow_style=False)

    def save_depth_weights(self, weights: DepthWeights) -> None:
        """Save depth weights to YAML.

        Args:
            weights: DepthWeights object to save
        """
        filepath = self.config_dir / "depth_weights.yaml"
        with open(filepath, 'w') as f:
            yaml.dump(weights.model_dump(), f, default_flow_style=False)

    def reset_to_defaults(self) -> None:
        """Reset all parameters to default values."""
        self.retrieval_params = RetrievalParameters()
        self.depth_weights = DepthWeights()
        # Save defaults
        self.save_retrieval_parameters(self.retrieval_params)
        self.save_depth_weights(self.depth_weights)

    def get_all_config(self) -> Dict[str, Any]:
        """Get all configuration as a dictionary.

        Returns:
            Dictionary containing all configuration
        """
        return {
            "retrieval_parameters": self.retrieval_params.model_dump(),
            "depth_weights": self.depth_weights.model_dump(),
            "nlp_config": self.nlp_config.model_dump(),
            "visualization_config": self.visualization_config.model_dump(),
            "app_settings": self.app_settings.model_dump(),
        }


# Global configuration instance
_config_loader: Optional[ConfigLoader] = None


def get_config() -> ConfigLoader:
    """Get the global configuration instance.

    Returns:
        ConfigLoader instance
    """
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader


def reload_config() -> ConfigLoader:
    """Reload configuration from files.

    Returns:
        Newly loaded ConfigLoader instance
    """
    global _config_loader
    _config_loader = ConfigLoader()
    return _config_loader


__all__ = [
    "ConfigLoader",
    "RetrievalParameters",
    "DepthWeights",
    "NLPConfig",
    "VisualizationConfig",
    "AppSettings",
    "get_config",
    "reload_config",
]
