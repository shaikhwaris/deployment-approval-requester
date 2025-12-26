"""Approval routing and logic."""

from typing import List, Dict, Any, Set
from .config import DeploymentConfig
from .risk import RiskCalculator
from .github import GitHubAPI


class ApprovalRequester:
    """Handles approval request logic and routing."""
    
    def __init__(self, config: DeploymentConfig, github_api: GitHubAPI):
        """Initialize approval requester.
        
        Args:
            config: DeploymentConfig instance
            github_api: GitHubAPI instance
        """
        self.config = config
        self.github_api = github_api
        self.risk_calculator = RiskCalculator(config)
    
    def process_deployment_request(
        self,
        service: str,
        environment: str,
        pr_number: int,
        changed_files: List[str],
        file_count: int = 0,
        lines_changed: int = 0,
        author: str = ''
    ) -> Dict[str, Any]:
        """Process a deployment approval request.
        
        Args:
            service: Name of the service
            environment: Target environment
            pr_number: Pull request number
            changed_files: List of changed file paths
            file_count: Total number of files changed
            lines_changed: Total number of lines changed
            author: PR author username
            
        Returns:
            Dict with approval information and outputs
        """
        # Check skip conditions
        skip_conditions = self.config.get_skip_approval_conditions()
        for condition in skip_conditions:
            if condition.get('author') and author == condition['author']:
                return {
                    'requires_approval': False,
                    'can_auto_merge': True,
                    'risk_level': 'low',
                    'approvers': [],
                    'approval_count': 0,
                    'reason': f"Auto-approved: author is {author}"
                }
        
        # Check auto-approve
        if self.config.should_auto_approve(service, environment, changed_files):
            return {
                'requires_approval': False,
                'can_auto_merge': True,
                'risk_level': 'low',
                'approvers': [],
                'approval_count': 0,
                'reason': 'Auto-approved: matches auto-approve patterns'
            }
        
        # Calculate risk level
        risk_level = self.risk_calculator.calculate_risk(
            service, environment, changed_files, file_count, lines_changed
        )
        
        # Get base approvers
        approvers = self.config.get_approvers_for_service(service, environment)
        
        # Add risk-based escalations
        additional_approvers = self.risk_calculator.get_additional_approvers(
            changed_files, file_count, lines_changed
        )
        
        # Merge approvers (deduplicate by team)
        all_approvers = self._merge_approvers(approvers, additional_approvers)
        
        # Calculate total approval count needed
        approval_count = sum(ap.get('required', 1) for ap in all_approvers)
        
        # Extract team and user reviewers
        team_reviewers = []
        user_reviewers = []
        
        for approver in all_approvers:
            team = approver.get('team', '')
            if team.startswith('@'):
                team = team[1:]
            
            # Check if it's a team (contains /) or user
            if '/' in team:
                team_reviewers.append(team)
            else:
                user_reviewers.append(team)
        
        # Request reviews
        if team_reviewers or user_reviewers:
            self.github_api.request_reviews(pr_number, user_reviewers, team_reviewers)
        
        # Post comment
        comment = self._generate_approval_comment(
            service, environment, risk_level, all_approvers, approval_count,
            changed_files, file_count, lines_changed
        )
        self.github_api.create_comment(pr_number, comment)
        
        return {
            'requires_approval': True,
            'can_auto_merge': False,
            'risk_level': risk_level,
            'approvers': all_approvers,
            'approval_count': approval_count,
            'team_reviewers': team_reviewers,
            'user_reviewers': user_reviewers
        }
    
    def _merge_approvers(
        self,
        base_approvers: List[Dict[str, Any]],
        additional_approvers: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Merge base and additional approvers, handling duplicates.
        
        Args:
            base_approvers: Base approvers from config
            additional_approvers: Additional approvers from risk escalations
            
        Returns:
            Merged list of approvers
        """
        approver_map: Dict[str, Dict[str, Any]] = {}
        
        # Add base approvers
        for approver in base_approvers:
            team = approver.get('team', '').lstrip('@')
            approver_map[team] = approver.copy()
        
        # Add/merge additional approvers
        for approver in additional_approvers:
            team = approver.get('team', '').lstrip('@')
            if team in approver_map:
                # Increase required count if needed
                existing_required = approver_map[team].get('required', 1)
                new_required = approver.get('required', 1)
                approver_map[team]['required'] = max(existing_required, new_required)
                # Add reason if present
                if 'reason' in approver:
                    approver_map[team]['reason'] = approver['reason']
            else:
                approver_map[team] = approver.copy()
        
        return list(approver_map.values())
    
    def _generate_approval_comment(
        self,
        service: str,
        environment: str,
        risk_level: str,
        approvers: List[Dict[str, Any]],
        approval_count: int,
        changed_files: List[str],
        file_count: int,
        lines_changed: int
    ) -> str:
        """Generate approval request comment for PR.
        
        Args:
            service: Service name
            environment: Environment name
            risk_level: Calculated risk level
            approvers: List of approvers
            approval_count: Total approvals needed
            changed_files: List of changed files
            file_count: Number of files changed
            lines_changed: Number of lines changed
            
        Returns:
            Markdown formatted comment
        """
        risk_emoji = {
            'low': '🟢',
            'medium': '🟡',
            'high': '🔴'
        }
        
        comment = f"""## 🚀 Deployment Approval Request

**Service:** `{service}`  
**Environment:** `{environment}`  
**Risk Level:** {risk_emoji.get(risk_level, '⚪')} **{risk_level.upper()}**

### 📊 Change Summary
- **Files Changed:** {file_count}
- **Lines Changed:** {lines_changed}

### ✅ Approval Requirements

**Total Approvals Required:** {approval_count}

"""
        
        if approvers:
            comment += "**Required Approvers:**\n\n"
            for i, approver in enumerate(approvers, 1):
                team = approver.get('team', '')
                required = approver.get('required', 1)
                reason = approver.get('reason', '')
                
                comment += f"{i}. **{team}** - {required} approval(s)"
                if reason:
                    comment += f" _(Reason: {reason})_"
                comment += "\n"
        else:
            comment += "No specific approvers configured.\n"
        
        comment += "\n### 📝 Changed Files\n\n"
        if changed_files:
            # Show first 20 files
            display_files = changed_files[:20]
            for file_path in display_files:
                comment += f"- `{file_path}`\n"
            if len(changed_files) > 20:
                comment += f"\n_... and {len(changed_files) - 20} more files_\n"
        else:
            comment += "_No files changed_\n"
        
        comment += "\n---\n"
        comment += "_This comment was automatically generated by Deployment Approval Requester_"
        
        return comment

