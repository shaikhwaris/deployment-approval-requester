"""Tests for risk calculation module."""

import pytest
from src.config import DeploymentConfig
from src.risk import RiskCalculator
import tempfile
import os


@pytest.fixture
def sample_config():
    """Create a sample config file."""
    config_content = """
version: 1

risk_escalations:
  - pattern: "payment/**"
    add_approver: "@company/security-team"
  - pattern: "database/**"
    add_approver: "@company/dba-team"
  - file_count_threshold: 10
    add_approver: "@company/architecture-team"
  - lines_changed_threshold: 1000
    add_approver: "@company/lead-engineer"
"""
    return config_content


def test_calculate_risk_low(sample_config):
    """Test low risk calculation."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        calculator = RiskCalculator(config)
        
        risk = calculator.calculate_risk(
            'test-service', 'development', ['src/utils.py'], 1, 10
        )
        assert risk == 'low'
    finally:
        os.unlink(config_path)


def test_calculate_risk_high(sample_config):
    """Test high risk calculation."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        calculator = RiskCalculator(config)
        
        # High risk: production + payment files
        risk = calculator.calculate_risk(
            'test-service', 'production', ['payment/processor.py'], 1, 10
        )
        assert risk in ['medium', 'high']
        
        # High risk: many files
        risk = calculator.calculate_risk(
            'test-service', 'production', ['src/file1.py'], 15, 10
        )
        assert risk in ['medium', 'high']
    finally:
        os.unlink(config_path)


def test_get_additional_approvers(sample_config):
    """Test getting additional approvers from escalations."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write(sample_config)
        f.flush()
        config_path = f.name
    
    try:
        config = DeploymentConfig(config_path)
        calculator = RiskCalculator(config)
        
        # Test pattern match
        approvers = calculator.get_additional_approvers(
            ['payment/processor.py'], 1, 10
        )
        assert len(approvers) > 0
        assert any('security-team' in str(a) for a in approvers)
        
        # Test file count threshold
        approvers = calculator.get_additional_approvers(
            ['src/file1.py'], 15, 10
        )
        assert len(approvers) > 0
        
        # Test lines changed threshold
        approvers = calculator.get_additional_approvers(
            ['src/file1.py'], 1, 1500
        )
        assert len(approvers) > 0
    finally:
        os.unlink(config_path)

