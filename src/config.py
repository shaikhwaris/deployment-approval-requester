"""Configuration file parsing and validation."""

import yaml
import os
from typing import Dict, List, Optional, Any
from pathlib import Path


class ConfigError(Exception):
    """Raised when there's an error parsing or validating the config file."""
    pass


class DeploymentConfig:
    """Parses and validates deployment configuration files."""
    
    def __init__(self, config_path: str):
        """Initialize config parser.
        
        Args:
            config_path: Path to the YAML configuration file
        """
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self._load_config()
        self._validate_config()
    
    def _load_config(self) -> None:
        """Load and parse the YAML configuration file."""
        if not os.path.exists(self.config_path):
            raise ConfigError(f"Config file not found: {self.config_path}")
        
        try:
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ConfigError(f"Invalid YAML syntax: {e}")
        except Exception as e:
            raise ConfigError(f"Error reading config file: {e}")
    
    def _validate_config(self) -> None:
        """Validate the configuration structure."""
        if not isinstance(self.config, dict):
            raise ConfigError("Config file must contain a YAML object")
        
        # Validate version
        if 'version' not in self.config:
            raise ConfigError("Config file must specify a 'version' field")
    
    def get_defaults(self) -> Dict[str, Any]:
        """Get default configuration values."""
        return self.config.get('defaults', {})
    
    def get_service_config(self, service: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific service.
        
        Args:
            service: Name of the service
            
        Returns:
            Service configuration dict or None if not found
        """
        services = self.config.get('services', {})
        return services.get(service)
    
    def get_service_rules(self, service: str, environment: str) -> List[Dict[str, Any]]:
        """Get rules for a specific service and environment.
        
        Args:
            service: Name of the service
            environment: Target environment
            
        Returns:
            List of matching rules
        """
        service_config = self.get_service_config(service)
        if not service_config:
            return []
        
        rules = service_config.get('rules', [])
        matching_rules = []
        
        for rule in rules:
            rule_env = rule.get('environment', '*')
            if rule_env == '*' or rule_env == environment:
                matching_rules.append(rule)
        
        return matching_rules
    
    def get_risk_escalations(self) -> List[Dict[str, Any]]:
        """Get risk escalation rules.
        
        Returns:
            List of risk escalation rules
        """
        return self.config.get('risk_escalations', [])
    
    def get_skip_approval_conditions(self) -> List[Dict[str, Any]]:
        """Get skip approval conditions.
        
        Returns:
            List of skip approval conditions
        """
        return self.config.get('skip_approval_conditions', [])
    
    def should_auto_approve(self, service: str, environment: str, changed_files: List[str]) -> bool:
        """Check if deployment should be auto-approved.
        
        Args:
            service: Name of the service
            environment: Target environment
            changed_files: List of changed file paths
            
        Returns:
            True if auto-approval should be granted
        """
        rules = self.get_service_rules(service, environment)
        
        for rule in rules:
            # Check if rule has auto_approve set to true
            if rule.get('auto_approve', False):
                return True
            
            # Check auto_approve_patterns
            patterns = rule.get('auto_approve_patterns', [])
            if patterns and self._matches_patterns(changed_files, patterns):
                return True
        
        # Check skip_approval_conditions
        skip_conditions = self.get_skip_approval_conditions()
        for condition in skip_conditions:
            if self._matches_skip_condition(condition, changed_files):
                return True
        
        return False
    
    def _matches_patterns(self, files: List[str], patterns: List[str]) -> bool:
        """Check if all files match any of the given patterns.
        
        Args:
            files: List of file paths
            patterns: List of glob patterns
            
        Returns:
            True if all files match at least one pattern
        """
        if not files:
            return False
        
        from fnmatch import fnmatch
        
        for file_path in files:
            matched = False
            for pattern in patterns:
                if fnmatch(file_path, pattern):
                    matched = True
                    break
            if not matched:
                return False
        
        return True
    
    def _matches_skip_condition(self, condition: Dict[str, Any], changed_files: List[str]) -> bool:
        """Check if skip condition matches.
        
        Args:
            condition: Skip condition dict
            changed_files: List of changed file paths
            
        Returns:
            True if condition matches
        """
        # Check author condition
        if 'author' in condition:
            # This will be checked separately in the main logic
            pass
        
        # Check all_changes_match pattern
        if 'all_changes_match' in condition:
            pattern = condition['all_changes_match']
            return self._matches_patterns(changed_files, [pattern])
        
        return False
    
    def get_approvers_for_service(self, service: str, environment: str) -> List[Dict[str, Any]]:
        """Get approvers required for a service and environment.
        
        Args:
            service: Name of the service
            environment: Target environment
            
        Returns:
            List of approver dicts with 'team' and 'required' fields
        """
        rules = self.get_service_rules(service, environment)
        approvers = []
        
        for rule in rules:
            rule_approvers = rule.get('approvers', [])
            approvers.extend(rule_approvers)
        
        return approvers

