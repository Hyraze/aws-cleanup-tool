#!/usr/bin/env python3
"""
Configuration management for AWS Cleanup Tool
"""

import json
import yaml
import os
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ConfigManager:
    """Manages configuration for the AWS cleanup tool"""
    
    def __init__(self, config_file: str = None):
        self.config_file = config_file or self._find_config_file()
        self.config = self._load_config()
    
    def _find_config_file(self) -> Optional[str]:
        """Find configuration file in common locations"""
        config_files = [
            'aws-cleanup-config.yaml',
            'aws-cleanup-config.yml',
            'aws-cleanup-config.json',
            os.path.expanduser('~/.aws-cleanup-config.yaml'),
            os.path.expanduser('~/.aws-cleanup-config.yml'),
            os.path.expanduser('~/.aws-cleanup-config.json'),
        ]
        
        for config_file in config_files:
            if os.path.exists(config_file):
                return config_file
        
        return None
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if not self.config_file or not os.path.exists(self.config_file):
            return self._get_default_config()
        
        try:
            with open(self.config_file, 'r') as f:
                if self.config_file.endswith('.json'):
                    return json.load(f)
                else:
                    return yaml.safe_load(f)
        except Exception as e:
            logger.warning(f"Failed to load config file {self.config_file}: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'default_region': 'us-east-1',
            'dry_run': False,
            'skip_confirmations': False,
            'verbose': False,
            'max_workers': 5,
            'retry_attempts': 3,
            'retry_delay': 1,
            'services': {
                'ec2': {
                    'enabled': True,
                    'include_terminated': False,
                    'include_protected': True
                },
                'ecs': {
                    'enabled': True,
                    'include_stopped': True
                },
                's3': {
                    'enabled': True,
                    'force_delete': True,
                    'include_versioned': True
                },
                'rds': {
                    'enabled': True,
                    'include_protected': True,
                    'skip_final_snapshot': True
                },
                'sagemaker': {
                    'enabled': True,
                    'include_stopped': True
                },
                'elb': {
                    'enabled': True,
                    'include_in_use': False
                },
                'asg': {
                    'enabled': True,
                    'include_in_use': False
                },
                'cloudformation': {
                    'enabled': True,
                    'include_protected': True
                }
            },
            'filters': {
                'tags': {
                    'exclude': [],
                    'include': []
                },
                'names': {
                    'exclude_patterns': [],
                    'include_patterns': []
                }
            },
            'logging': {
                'level': 'INFO',
                'format': '%(asctime)s - %(levelname)s - %(message)s',
                'file': None
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key (supports dot notation)"""
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_service_config(self, service: str) -> Dict[str, Any]:
        """Get configuration for a specific service"""
        return self.get(f'services.{service}', {})
    
    def is_service_enabled(self, service: str) -> bool:
        """Check if a service is enabled"""
        return self.get(f'services.{service}.enabled', True)
    
    def get_filters(self) -> Dict[str, Any]:
        """Get filter configuration"""
        return self.get('filters', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return self.get('logging', {})
    
    def save_config(self, config_file: str = None) -> bool:
        """Save current configuration to file"""
        if not config_file:
            config_file = self.config_file
        
        if not config_file:
            logger.error("No config file specified for saving")
            return False
        
        try:
            with open(config_file, 'w') as f:
                if config_file.endswith('.json'):
                    json.dump(self.config, f, indent=2)
                else:
                    yaml.dump(self.config, f, default_flow_style=False)
            logger.info(f"Configuration saved to {config_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to save config to {config_file}: {e}")
            return False
    
    def update_config(self, updates: Dict[str, Any]) -> None:
        """Update configuration with new values"""
        def deep_update(d, u):
            for k, v in u.items():
                if isinstance(v, dict):
                    d[k] = deep_update(d.get(k, {}), v)
                else:
                    d[k] = v
            return d
        
        self.config = deep_update(self.config, updates)
    
    def create_sample_config(self, config_file: str = 'aws-cleanup-config.yaml') -> bool:
        """Create a sample configuration file"""
        try:
            with open(config_file, 'w') as f:
                yaml.dump(self._get_default_config(), f, default_flow_style=False)
            logger.info(f"Sample configuration created at {config_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to create sample config: {e}")
            return False

def load_config(config_file: str = None) -> ConfigManager:
    """Load configuration manager"""
    return ConfigManager(config_file)
