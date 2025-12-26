#!/usr/bin/env python3
"""Main entry point for Deployment Approval Requester GitHub Action."""

import os
import sys
import json
from typing import Any
from src.config import DeploymentConfig, ConfigError
from src.github import GitHubAPI
from src.approver import ApprovalRequester


def get_input(name: str, required: bool = False, default: str = '') -> str:
    """Get GitHub Actions input.
    
    Args:
        name: Input name
        required: Whether input is required
        default: Default value if not provided
        
    Returns:
        Input value
    """
    env_name = f"INPUT_{name.upper().replace('-', '_')}"
    value = os.environ.get(env_name, default)
    
    if required and not value:
        print(f"::error::Required input '{name}' is missing")
        sys.exit(1)
    
    return value


def set_output(name: str, value: Any) -> None:
    """Set GitHub Actions output.
    
    Args:
        name: Output name
        value: Output value (will be JSON serialized)
    """
    # GITHUB_OUTPUT is a file path that GitHub Actions uses to capture outputs
    # In local/test environments, it may not be set and defaults to stdout
    output_file = os.environ.get('GITHUB_OUTPUT')
    
    # Format: name=value
    if isinstance(value, (dict, list)):
        value = json.dumps(value)
    
    # Convert to string
    output_value = str(value)
    
    if output_file:
        # GitHub Actions environment: write to the GITHUB_OUTPUT file
        with open(output_file, 'a') as f:
            f.write(f"{name}={output_value}\n")
    else:
        # Local/test environment: write to stdout
        print(f"{name}={output_value}")


def main():
    """Main execution function."""
    try:
        # Get inputs
        config_path = get_input('config-path', default='.github/deployment-config.yml')
        service = get_input('service', required=True)
        environment = get_input('environment', required=True)
        github_token = get_input('github-token', required=True)
        pr_number_str = get_input('pr-number', default='')
        repository = get_input('repository', default='')
        
        # Parse PR number
        pr_number = None
        if pr_number_str:
            try:
                pr_number = int(pr_number_str)
            except ValueError:
                print(f"::warning::Invalid PR number: {pr_number_str}")
        
        # If PR number not provided, try to get from context
        if not pr_number:
            pr_ref = os.environ.get('GITHUB_REF', '')
            if '/pull/' in pr_ref:
                try:
                    pr_number = int(pr_ref.split('/pull/')[1].split('/')[0])
                except (ValueError, IndexError):
                    pass
        
        if not pr_number:
            print("::error::PR number is required but could not be determined")
            sys.exit(1)
        
        # Initialize GitHub API
        github_api = GitHubAPI(github_token, '', '')
        owner, repo = github_api.parse_repository(repository)
        github_api.owner = owner
        github_api.repo = repo
        
        print(f"Processing deployment approval for {service} -> {environment}")
        print(f"Repository: {owner}/{repo}")
        print(f"PR: #{pr_number}")
        
        # Load configuration
        try:
            config = DeploymentConfig(config_path)
            print(f"✓ Loaded configuration from {config_path}")
        except ConfigError as e:
            print(f"::error::Config error: {e}")
            sys.exit(1)
        
        # Get PR information
        try:
            changed_files = github_api.get_pr_files(pr_number)
            pr_stats = github_api.get_pr_stats(pr_number)
            author = github_api.get_pr_author(pr_number)
            
            print(f"✓ Found {len(changed_files)} changed files")
            print(f"✓ PR stats: {pr_stats['files']} files, {pr_stats['total_lines']} lines")
        except Exception as e:
            print(f"::error::Failed to fetch PR information: {e}")
            sys.exit(1)
        
        # Process approval request
        approver = ApprovalRequester(config, github_api)
        
        result = approver.process_deployment_request(
            service=service,
            environment=environment,
            pr_number=pr_number,
            changed_files=changed_files,
            file_count=pr_stats['files'],
            lines_changed=pr_stats['total_lines'],
            author=author
        )
        
        # Set outputs
        set_output('approvers', json.dumps(result.get('approvers', [])))
        set_output('approval-count', result.get('approval_count', 0))
        set_output('risk-level', result.get('risk_level', 'low'))
        set_output('can-auto-merge', 'true' if result.get('can_auto_merge') else 'false')
        set_output('requires-approval', 'true' if result.get('requires_approval') else 'false')
        
        # Print summary
        print("\n" + "="*50)
        print("DEPLOYMENT APPROVAL SUMMARY")
        print("="*50)
        print(f"Risk Level: {result.get('risk_level', 'unknown').upper()}")
        print(f"Requires Approval: {result.get('requires_approval', False)}")
        print(f"Can Auto-Merge: {result.get('can_auto_merge', False)}")
        print(f"Approvals Required: {result.get('approval_count', 0)}")
        
        if result.get('approvers'):
            print("\nRequired Approvers:")
            for approver in result.get('approvers', []):
                team = approver.get('team', '')
                required = approver.get('required', 1)
                print(f"  - {team}: {required} approval(s)")
        
        if result.get('reason'):
            print(f"\nReason: {result.get('reason')}")
        
        print("="*50)
        print("\n✓ Approval request processed successfully")
        
    except Exception as e:
        print(f"::error::Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

