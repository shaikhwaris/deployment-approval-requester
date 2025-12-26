"""Risk level calculation based on change patterns."""

from typing import List, Dict, Any
from fnmatch import fnmatch


class RiskCalculator:
    """Calculates risk level based on changed files and patterns."""
    
    RISK_LEVELS = ['low', 'medium', 'high']
    
    def __init__(self, config: Any):
        """Initialize risk calculator.
        
        Args:
            config: DeploymentConfig instance
        """
        self.config = config
    
    def calculate_risk(
        self,
        service: str,
        environment: str,
        changed_files: List[str],
        file_count: int = 0,
        lines_changed: int = 0
    ) -> str:
        """Calculate risk level for a deployment.
        
        Args:
            service: Name of the service
            environment: Target environment
            changed_files: List of changed file paths
            file_count: Total number of files changed
            lines_changed: Total number of lines changed
            
        Returns:
            Risk level: 'low', 'medium', or 'high'
        """
        risk_score = 0
        
        # Base risk by environment
        if environment == 'production':
            risk_score += 2
        elif environment == 'staging':
            risk_score += 1
        
        # Check risk escalation patterns
        escalations = self.config.get_risk_escalations()
        for escalation in escalations:
            if self._matches_escalation(escalation, changed_files, file_count, lines_changed):
                risk_score += 1
        
        # High file count threshold
        if 'file_count_threshold' in str(escalations):
            for escalation in escalations:
                threshold = escalation.get('file_count_threshold')
                if threshold and file_count >= threshold:
                    risk_score += 1
        
        # High lines changed threshold
        for escalation in escalations:
            threshold = escalation.get('lines_changed_threshold')
            if threshold and lines_changed >= threshold:
                risk_score += 1
        
        # Check for high-risk file patterns
        high_risk_patterns = [
            '**/payment/**',
            '**/database/**',
            '**/security/**',
            '**/auth/**',
            '**/*secret*',
            '**/*password*',
            '**/*key*',
        ]
        
        for file_path in changed_files:
            for pattern in high_risk_patterns:
                if fnmatch(file_path, pattern):
                    risk_score += 2
                    break
        
        # Determine risk level
        if risk_score >= 4:
            return 'high'
        elif risk_score >= 2:
            return 'medium'
        else:
            return 'low'
    
    def _matches_escalation(
        self,
        escalation: Dict[str, Any],
        changed_files: List[str],
        file_count: int,
        lines_changed: int
    ) -> bool:
        """Check if escalation pattern matches.
        
        Args:
            escalation: Escalation rule dict
            changed_files: List of changed file paths
            file_count: Total number of files changed
            lines_changed: Total number of lines changed
            
        Returns:
            True if escalation matches
        """
        # Pattern-based escalation
        if 'pattern' in escalation:
            pattern = escalation['pattern']
            for file_path in changed_files:
                if fnmatch(file_path, pattern):
                    return True
        
        # File count threshold
        if 'file_count_threshold' in escalation:
            threshold = escalation.get('file_count_threshold')
            if threshold and file_count >= threshold:
                return True
        
        # Lines changed threshold
        if 'lines_changed_threshold' in escalation:
            threshold = escalation.get('lines_changed_threshold')
            if threshold and lines_changed >= threshold:
                return True
        
        return False
    
    def get_additional_approvers(
        self,
        changed_files: List[str],
        file_count: int = 0,
        lines_changed: int = 0
    ) -> List[Dict[str, Any]]:
        """Get additional approvers based on risk escalations.
        
        Args:
            changed_files: List of changed file paths
            file_count: Total number of files changed
            lines_changed: Total number of lines changed
            
        Returns:
            List of additional approver dicts
        """
        additional_approvers = []
        escalations = self.config.get_risk_escalations()
        
        for escalation in escalations:
            if self._matches_escalation(escalation, changed_files, file_count, lines_changed):
                approver = escalation.get('add_approver')
                if approver:
                    additional_approvers.append({
                        'team': approver,
                        'required': 1,
                        'reason': self._get_escalation_reason(escalation)
                    })
        
        return additional_approvers
    
    def _get_escalation_reason(self, escalation: Dict[str, Any]) -> str:
        """Get human-readable reason for escalation.
        
        Args:
            escalation: Escalation rule dict
            
        Returns:
            Reason string
        """
        if 'pattern' in escalation:
            return f"Matches pattern: {escalation['pattern']}"
        elif 'file_count_threshold' in escalation:
            return f"Large changeset: {escalation['file_count_threshold']}+ files"
        elif 'lines_changed_threshold' in escalation:
            return f"Large changeset: {escalation['lines_changed_threshold']}+ lines"
        return "Risk escalation triggered"

