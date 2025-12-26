"""GitHub API interactions."""

import os
import json
import requests
from typing import List, Dict, Any, Optional, Tuple


class GitHubAPI:
    """Handles GitHub API interactions."""
    
    def __init__(self, token: str, owner: str, repo: str):
        """Initialize GitHub API client.
        
        Args:
            token: GitHub personal access token
            owner: Repository owner
            repo: Repository name
        """
        self.token = token
        self.owner = owner
        self.repo = repo
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
    
    def get_pr_files(self, pr_number: int) -> List[str]:
        """Get list of changed files in a PR.
        
        Args:
            pr_number: Pull request number
            
        Returns:
            List of file paths
        """
        url = f"{self.base_url}/repos/{self.owner}/{self.repo}/pulls/{pr_number}/files"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            files_data = response.json()
            return [file['filename'] for file in files_data]
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to fetch PR files: {e}")
    
    def get_pr_info(self, pr_number: int) -> Dict[str, Any]:
        """Get PR information.
        
        Args:
            pr_number: Pull request number
            
        Returns:
            PR information dict
        """
        url = f"{self.base_url}/repos/{self.owner}/{self.repo}/pulls/{pr_number}"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            raise Exception(f"GitHub API request timeout for PR #{pr_number}")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to fetch PR info: {e}")
    
    def get_pr_stats(self, pr_number: int) -> Dict[str, int]:
        """Get PR statistics (files changed, additions, deletions).
        
        Args:
            pr_number: Pull request number
            
        Returns:
            Dict with 'files', 'additions', 'deletions', 'total_lines'
        """
        pr_info = self.get_pr_info(pr_number)
        
        return {
            'files': pr_info.get('changed_files', 0),
            'additions': pr_info.get('additions', 0),
            'deletions': pr_info.get('deletions', 0),
            'total_lines': pr_info.get('additions', 0) + pr_info.get('deletions', 0)
        }
    
    def request_reviews(self, pr_number: int, reviewers: List[str], team_reviewers: List[str]) -> None:
        """Request reviews from users and teams.
        
        Args:
            pr_number: Pull request number
            reviewers: List of GitHub usernames
            team_reviewers: List of team slugs (e.g., 'company/team-name')
        """
        url = f"{self.base_url}/repos/{self.owner}/{self.repo}/pulls/{pr_number}/requested_reviewers"
        
        # Remove @ prefix if present
        reviewers = [r.lstrip('@') for r in reviewers]
        team_reviewers = [t.lstrip('@') for t in team_reviewers]
        
        payload = {}
        if reviewers:
            payload['reviewers'] = reviewers
        if team_reviewers:
            payload['team_reviewers'] = team_reviewers
        
        if not payload:
            return
        
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            # Log but don't fail - review requests might already exist
            print(f"Warning: Failed to request reviews: {e}")
    
    def create_comment(self, pr_number: int, body: str) -> None:
        """Create a comment on a PR.
        
        Args:
            pr_number: Pull request number
            body: Comment body (markdown supported)
        """
        url = f"{self.base_url}/repos/{self.owner}/{self.repo}/issues/{pr_number}/comments"
        
        payload = {"body": body}
        
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to create PR comment: {e}")
    
    def get_pr_author(self, pr_number: int) -> str:
        """Get PR author username.
        
        Args:
            pr_number: Pull request number
            
        Returns:
            Author username
        """
        pr_info = self.get_pr_info(pr_number)
        return pr_info.get('user', {}).get('login', '')
    
    def parse_repository(self, repo_string: Optional[str] = None) -> Tuple[str, str]:
        """Parse repository string into owner and repo.
        
        Args:
            repo_string: Repository string in format 'owner/repo' or None
            
        Returns:
            Tuple of (owner, repo)
        """
        if repo_string:
            parts = repo_string.split('/')
            if len(parts) == 2:
                return parts[0], parts[1]
        
        # Fallback to environment variables
        owner = os.environ.get('GITHUB_REPOSITORY_OWNER', '')
        repo = os.environ.get('GITHUB_REPOSITORY', '').split('/')[-1] if os.environ.get('GITHUB_REPOSITORY') else ''
        
        if not owner or not repo:
            raise ValueError("Could not determine repository owner and name")
        
        return owner, repo

