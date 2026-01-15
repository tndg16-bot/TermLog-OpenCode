"""
Configuration management
"""
import yaml
from pathlib import Path


DEFAULT_CONFIG = {
    'vault_name': 'papa-notes',
    'folder_path': 'TermLog-logs',
    'ollama_endpoint': 'http://localhost:11434',
    'ollama_model': 'llama3',
    'obsidian_api_key': 'e02a92151916c4bad4894534f03c58f745d44bf5fa6e0c21fe77c8dd6acce56e',
    'obsidian_endpoint': 'http://127.0.0.1:27123'
}


def load_config(config_path: Path) -> dict:
    """
    Load configuration from file or use defaults
    
    Args:
        config_path: Path to config file
    
    Returns:
        dict: Configuration dictionary
    """
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}
            return {**DEFAULT_CONFIG, **config}
        except Exception as e:
            print(f'Warning: Failed to load config, using defaults: {e}')
            return DEFAULT_CONFIG.copy()
    else:
        # Create default config file
        save_config(config_path, DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()


def save_config(config_path: Path, config: dict) -> bool:
    """
    Save configuration to file
    
    Args:
        config_path: Path to config file
        config: Configuration dictionary
    
    Returns:
        bool: True if successful
    """
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(config, f, default_flow_style=False, allow_unicode=True)
        return True
    except Exception as e:
        print(f'Error saving config: {e}')
        return False
