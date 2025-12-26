"""Tests for config module."""

import pytest
import tempfile
import os
from src.config import DeploymentConfig, ConfigError


@pytest.fixture
def sample_config():
    """Create a sample config file."""
    config_content = """
version: 1

defaults:
  approval_timeout_hours: 24
  require_approval: true

services:
  payment-service:
    rules:
      - environment: production
        approvers:
          - team: "@company/payment-team"
            required: 2
          - team: "@company/security-team"
            required: 1
        auto_approve_patterns:
          - "docs/**"
          - "README.md"
      
      - environment: staging
        approvers:
          - team: "@company/payment-team"
            required: 1
      
      - environment: development
        auto_approve: true

  admin-dashboard:
    rules:
      - environment: "*"
        approvers:
          - team: "@company/frontend-team"
            required: 1

risk_escalations:
  - pattern: "payment/**"
    add_approver: "@company/security-team"
  - pattern: "database/**"
    add_approver: "@company/dba-team"
  - file_count_threshold: 500
    add_approver: "@company/architecture-team"

skip_approval_conditions:
  - author: "dependabot"
  - all_changes_match: "docs/**"
"""
    return config_content


def test_load_config(sample_config):
    """Test loading a valid config file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        assert config.config['version'] == 1
        assert 'services' in config.config
    finally:
        os.unlink(config_path)


def test_get_service_config(sample_config):
    """Test getting service configuration."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        service_config = config.get_service_config('payment-service')
        assert service_config is not None
        assert 'rules' in service_config
        
        # Test non-existent service
        assert config.get_service_config('non-existent') is None
    finally:
        os.unlink(config_path)


def test_get_service_rules(sample_config):
    """Test getting service rules for environment."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        
        # Test production rules
        rules = config.get_service_rules('payment-service', 'production')
        assert len(rules) == 1
        assert rules[0]['environment'] == 'production'
        
        # Test wildcard rules
        rules = config.get_service_rules('admin-dashboard', 'staging')
        assert len(rules) == 1
    finally:
        os.unlink(config_path)


def test_auto_approve(sample_config):
    """Test auto-approve logic."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        
        # Test auto-approve for development
        assert config.should_auto_approve('payment-service', 'development', ['src/main.py'])
        
        # Test auto-approve patterns
        assert config.should_auto_approve(
            'payment-service', 'production', ['docs/README.md']
        )
        
        # Test skip condition
        assert config.should_auto_approve(
            'payment-service', 'production', ['docs/guide.md']
        )
        
        # Test no auto-approve
        assert not config.should_auto_approve(
            'payment-service', 'production', ['src/payment.py']
        )
    finally:
        os.unlink(config_path)


def test_invalid_config():
    """Test handling invalid config files."""
    # Test missing file
    with pytest.raises(ConfigError):
        DeploymentConfig('/nonexistent/file.yml')
    
    # Test invalid YAML
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("invalid: yaml: content: [")
        f.flush()
        config_path = f.name
    
    try:
        with pytest.raises(ConfigError):
            DeploymentConfig(config_path)
    finally:
        os.unlink(config_path)

