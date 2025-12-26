# Deployment Approval Requester

🚀 An intelligent GitHub Action that automatically routes deployment approval requests to the correct teams and people based on service, environment, change patterns, and risk level.

## Features

- ✅ **Intelligent Routing** - Automatically routes approvals based on service and environment
- 🎯 **Risk-Aware** - Calculates risk levels and escalates based on change patterns
- 🔄 **Auto-Approve** - Supports auto-approval for low-risk changes (docs, dependabot, etc.)
- 👥 **Team Support** - Integrates with GitHub teams and supports multiple approval levels
- 📊 **Rich PR Comments** - Posts detailed approval requirements and change summaries
- 🔧 **Flexible Configuration** - YAML-based configuration with powerful pattern matching

## Quick Start

### 1. Create Configuration File

Create `.github/deployment-config.yml` in your repository:

```yaml
version: 1

services:
  my-service:
    rules:
      - environment: production
        approvers:
          - team: "@company/my-team"
            required: 2
      - environment: staging
        approvers:
          - team: "@company/my-team"
            required: 1
```

### 2. Add to Workflow

Add the action to your GitHub Actions workflow:

```yaml
name: Deployment Approval

on:
  pull_request:
    types: [opened, synchronize]

jobs:
  request-approval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Request deployment approval
        uses: your-username/deployment-approval-requester@v1
        with:
          config-path: '.github/deployment-config.yml'
          service: 'my-service'
          environment: 'production'
          github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3. Configure Permissions

Make sure your workflow has the necessary permissions:

```yaml
permissions:
  pull-requests: write
  contents: read
```

## Inputs

| Input | Required | Default | Description |
|-------|----------|---------|-------------|
| `config-path` | No | `.github/deployment-config.yml` | Path to deployment rules config file |
| `service` | Yes | - | Name of service being deployed |
| `environment` | Yes | - | Target environment (e.g., "production", "staging") |
| `github-token` | Yes | - | GitHub token for API calls |
| `pr-number` | No | - | PR number (auto-detected if not provided) |
| `repository` | No | - | Repository in format `owner/repo` (auto-detected if not provided) |

## Outputs

| Output | Description |
|--------|-------------|
| `approvers` | JSON list of required approvers |
| `approval-count` | Number of approvals needed |
| `risk-level` | Risk level: `low`, `medium`, or `high` |
| `can-auto-merge` | Whether the deployment can be auto-merged |
| `requires-approval` | Whether approval is required |

## Example Usage

### Basic Example

```yaml
- name: Request approval
  uses: your-username/deployment-approval-requester@v1
  with:
    service: 'payment-service'
    environment: 'production'
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### With Custom Config

```yaml
- name: Request approval
  uses: your-username/deployment-approval-requester@v1
  with:
    config-path: '.github/custom-deployment-config.yml'
    service: 'api-service'
    environment: 'staging'
    github-token: ${{ secrets.GITHUB_TOKEN }}
    pr-number: ${{ github.event.pull_request.number }}
```

### Using Outputs

```yaml
- name: Request approval
  id: approval
  uses: your-username/deployment-approval-requester@v1
  with:
    service: 'my-service'
    environment: 'production'
    github-token: ${{ secrets.GITHUB_TOKEN }}

- name: Check if approval needed
  if: steps.approval.outputs.requires-approval == 'true'
  run: |
    echo "Approval required: ${{ steps.approval.outputs.approval-count }} approvals"
    echo "Risk level: ${{ steps.approval.outputs.risk-level }}"
```

### Quick Configuration Example

```yaml
version: 1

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

risk_escalations:
  - pattern: "payment/**"
    add_approver: "@company/security-team"
  - pattern: "database/**"
    add_approver: "@company/dba-team"

skip_approval_conditions:
  - author: "dependabot"
  - all_changes_match: "docs/**"
```

## How It Works

1. **Parse Configuration** - Reads and validates the deployment config file
2. **Detect Context** - Extracts service, environment, and changed files from PR
3. **Calculate Risk** - Analyzes change patterns to determine risk level
4. **Determine Approvers** - Matches against rules to find required approvers
5. **Check Auto-Approve** - Skips approval if change is safe (docs-only, etc.)
6. **Request Approvals** - Creates GitHub PR review requests and comments
7. **Post Summary** - Posts a detailed comment with approval requirements


### Local Testing

```bash
# Set environment variables
export INPUT_SERVICE=my-service
export INPUT_ENVIRONMENT=production
export INPUT_GITHUB_TOKEN=your-token
export INPUT_CONFIG_PATH=.github/deployment-config.yml
export GITHUB_REPOSITORY=owner/repo

# Run the action
python main.py
```

## License

MIT License - see LICENSE file for details.


