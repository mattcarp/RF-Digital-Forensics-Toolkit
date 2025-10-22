# CI/CD Pipeline Setup Guide

## Quick Start (5 Minutes)

### 1. Enable GitHub Features

```bash
# In your GitHub repository:
# Settings → Code security and analysis
☑ Dependabot alerts
☑ Dependabot security updates
☑ Code scanning (CodeQL)
```

### 2. Add Optional Secrets (Recommended)

Navigate to: **Settings → Secrets and variables → Actions → New repository secret**

```
SNYK_TOKEN=<your-snyk-token>           # From snyk.io (free tier available)
OPENAI_API_KEY=<your-openai-key>       # For AI code reviews (optional)
CODECOV_TOKEN=<your-codecov-token>     # For coverage tracking (optional)
```

### 3. Push to GitHub

```bash
git add .github/ pytest.ini docs/CI-CD-SETUP.md
git commit -m "feat: add comprehensive CI/CD pipeline

- Multi-stage security scanning
- AI-powered code review
- Automated testing with coverage
- Auto-fix for common issues
- Dependabot configuration

🤖 Generated with Claude Code"
git push
```

### 4. Create a Test PR

```bash
git checkout -b test-ci-pipeline
echo "# Test" >> TEST.md
git add TEST.md
git commit -m "test: verify CI pipeline"
git push -u origin test-ci-pipeline
# Create PR on GitHub
```

**Done!** Watch the Actions tab to see your pipeline in action.

---

## Detailed Setup

### Prerequisites

- GitHub repository with Actions enabled
- Python 3.10+ project
- pytest-based test suite (even if minimal)

### Pipeline Components

#### 1. Main CI Pipeline (`ci.yml`)

**Always runs on:** Every PR and push to main/develop

**Checks:**
- ✅ Code formatting (Black)
- ✅ Linting (Ruff)
- ✅ Type checking (mypy)
- ✅ Security scanning (Bandit)
- ✅ Secret detection (TruffleHog)
- ✅ Tests with coverage (pytest)
- ✅ Dependency vulnerabilities (pip-audit)

**Time:** ~5-8 minutes

#### 2. Security Scanning (`security.yml`)

**Runs on:** Daily at 2 AM UTC, PRs to main

**Scans:**
- 🔒 SAST (Semgrep, CodeQL)
- 🔒 Dependency scanning (Snyk, Safety)
- 🔒 Container scanning (Trivy)
- 🔒 License compliance
- 🔒 SBOM generation

**Time:** ~8-12 minutes

#### 3. AI Code Review (`ai-review.yml`)

**Runs on:** Every PR

**Features:**
- 🤖 AI-powered line-by-line review
- 📊 Complexity analysis
- 📝 Documentation quality check
- 🧪 Test coverage analysis
- 🏷️ Auto-labeling PRs

**Time:** ~3-5 minutes

#### 4. Auto-Fix (`auto-fix.yml`)

**Runs on:** Every PR

**Fixes:**
- ✨ Code formatting (auto-commit)
- 📦 Import sorting
- 🔧 Common lint issues
- 🔐 Security patterns

**Time:** ~2-3 minutes

#### 5. Dependabot (`dependabot.yml`)

**Runs:** Weekly on Mondays

**Updates:**
- 📦 Python dependencies
- 🔄 GitHub Actions versions
- 🐳 Docker base images

---

## Configuration Options

### Adjust Test Coverage Threshold

Edit `pytest.ini`:

```ini
[pytest]
addopts =
    --cov-fail-under=80  # Change from 60 to 80 for stricter coverage
```

### Customize Dependabot Schedule

Edit `.github/dependabot.yml`:

```yaml
schedule:
  interval: "daily"  # Change from "weekly" to "daily"
```

### Add Custom Security Rules

Create `.semgrep/rules.yml`:

```yaml
rules:
  - id: rf-hardcoded-frequency
    patterns:
      - pattern: frequency = $VALUE
    message: "Avoid hardcoding RF frequencies"
    languages: [python]
    severity: WARNING
```

### Adjust Complexity Thresholds

Edit `.github/workflows/ai-review.yml`:

```yaml
- name: Check for high complexity
  run: |
    xenon --max-absolute A --max-modules A --max-average A src/
```

---

## Secret Management

### Required Secrets (None!)

The pipeline works out-of-the-box without any secrets.

### Optional Secrets (Enhanced Features)

| Secret | Purpose | Free Tier? | Get It From |
|--------|---------|------------|-------------|
| `SNYK_TOKEN` | Advanced vulnerability scanning | ✅ Yes (200 tests/month) | [snyk.io](https://snyk.io) |
| `OPENAI_API_KEY` | AI code reviews | ❌ No (pay-per-use) | [openai.com](https://platform.openai.com) |
| `CODECOV_TOKEN` | Coverage badges & reports | ✅ Yes (unlimited public repos) | [codecov.io](https://codecov.io) |

### Adding Secrets

```bash
# Via GitHub UI:
# Settings → Secrets and variables → Actions → New repository secret

# Or via GitHub CLI:
gh secret set SNYK_TOKEN
gh secret set OPENAI_API_KEY
gh secret set CODECOV_TOKEN
```

---

## Branch Protection Setup

Recommended settings for `main` branch:

### 1. Enable Branch Protection

**Settings → Branches → Add rule**

- Branch name pattern: `main`

### 2. Required Status Checks

Select these checks:
- ✅ `Code Quality & Linting`
- ✅ `Test Suite (Python 3.11)` (or all Python versions)
- ✅ `Secret Detection`
- ✅ `Dependency Vulnerability Scan`

### 3. Additional Settings

```
☑ Require a pull request before merging
  ☑ Require approvals (1)
  ☑ Dismiss stale pull request approvals when new commits are pushed

☑ Require conversation resolution before merging

☑ Do not allow bypassing the above settings
```

---

## Troubleshooting

### Tests Fail in CI but Pass Locally

**Problem:** Hardware dependencies, environment differences

**Solution:**
```yaml
# In ci.yml, tests run with MOCK_HARDWARE=true
env:
  MOCK_HARDWARE: "true"

# Update your test files to check this:
import os
if os.getenv('MOCK_HARDWARE') == 'true':
    # Use mocks
    sdr = MockSDRplay()
else:
    # Use real hardware
    sdr = SDRplay()
```

### Auto-Fix Not Working

**Problem:** Fork PRs can't auto-commit (security restriction)

**Solution:**
```yaml
# auto-fix.yml already includes this check:
if: github.event.pull_request.head.repo.full_name == github.repository
```

For fork PRs, manually apply fixes:
```bash
git fetch origin
git checkout <pr-branch>
black src/ tests/
ruff check --fix src/ tests/
git commit -am "style: apply formatting"
git push
```

### CodeQL Fails on First Run

**Problem:** Large codebase, complex dependencies

**Solution:**
```yaml
# In security.yml, increase timeout:
- name: Perform CodeQL Analysis
  uses: github/codeql-action/analyze@v3
  timeout-minutes: 30  # Add this
```

### Dependabot PRs Failing Tests

**Problem:** Dependency update breaks compatibility

**Solution:**
1. Review the failing test logs
2. Check dependency changelog for breaking changes
3. Either:
   - Update code to handle new API
   - Pin dependency to working version
   - Close Dependabot PR and investigate further

```bash
# Pin specific version:
echo "problematic-package==1.2.3" >> requirements-core.txt
```

### Rate Limit Errors

**Problem:** Too many API calls to external services

**Solution:**
```yaml
# Reduce frequency of security scans:
schedule:
  - cron: '0 2 * * 1'  # Weekly instead of daily
```

---

## Performance Optimization

### Speed Up CI Runs

#### 1. Use Caching Effectively

Already configured in workflows:
```yaml
- uses: actions/setup-python@v5
  with:
    cache: 'pip'  # Caches pip dependencies
```

#### 2. Run Jobs in Parallel

Workflows already use job dependencies:
```yaml
needs: []  # Runs immediately (parallel)
needs: [job1, job2]  # Waits for dependencies
```

#### 3. Conditional Job Execution

```yaml
# Only run expensive tests on main branch:
if: github.ref == 'refs/heads/main'
```

#### 4. Skip CI for Docs-Only Changes

Add to commit message:
```bash
git commit -m "docs: update README [skip ci]"
```

### Reduce Costs (GitHub Actions Minutes)

#### Free Tier Limits
- **Public repos:** Unlimited
- **Private repos:** 2,000 minutes/month

#### Optimization Tips
```yaml
# Use smaller runners for simple jobs
runs-on: ubuntu-latest  # 2-core (cheapest)
# vs
runs-on: ubuntu-latest-8-core  # 8-core (expensive)

# Skip redundant checks
if: github.event_name == 'pull_request'  # Only on PRs
```

---

## Integration with Claude Code

### Workflow with AI Assistant

```bash
# 1. Claude Code generates feature
$ cd project
$ claude
> Implement JWT authentication for API

# 2. Claude writes code, you review

# 3. Create PR
$ git checkout -b feature/jwt-auth
$ git add .
$ git commit -m "feat: add JWT authentication"
$ git push -u origin feature/jwt-auth
$ gh pr create

# 4. CI pipeline runs automatically
# - Auto-fix formats code
# - Tests run
# - AI review comments appear
# - Security scans complete

# 5. Review AI feedback
# If issues found, Claude can fix:
> Fix the issues mentioned in the CI pipeline

# 6. CI runs again with fixes

# 7. Manual approval (you)
$ gh pr merge
```

### Pre-Push Checks (Save CI Time)

Create `.git/hooks/pre-push`:

```bash
#!/bin/bash
echo "🔍 Running pre-push checks..."

# Format check
black --check src/ tests/ || exit 1

# Lint check
ruff check src/ tests/ || exit 1

# Quick tests
pytest tests/ -x --ff || exit 1

echo "✅ Pre-push checks passed!"
```

Make executable:
```bash
chmod +x .git/hooks/pre-push
```

---

## Monitoring & Alerts

### GitHub Notifications

**Settings → Notifications → Actions**

Configure when to receive notifications:
- ☑ Only notify on workflow failures
- ☑ Send email notifications
- ☑ Send mobile push notifications

### Status Badges

Add to `README.md`:

```markdown
![CI](https://github.com/mattcarp/RF-Digital-Forensics-Toolkit/actions/workflows/ci.yml/badge.svg)
![Security](https://github.com/mattcarp/RF-Digital-Forensics-Toolkit/actions/workflows/security.yml/badge.svg)
[![codecov](https://codecov.io/gh/mattcarp/RF-Digital-Forensics-Toolkit/branch/main/graph/badge.svg)](https://codecov.io/gh/mattcarp/RF-Digital-Forensics-Toolkit)
```

### Slack Integration (Optional)

Create `.github/workflows/notify.yml`:

```yaml
name: Slack Notifications

on:
  workflow_run:
    workflows: ["CI Pipeline", "Security Scanning"]
    types: [completed]

jobs:
  notify:
    runs-on: ubuntu-latest
    steps:
      - name: Send Slack notification
        uses: 8398a7/action-slack@v3
        with:
          status: ${{ job.status }}
          webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

---

## Advanced Features

### Self-Hosted Runners (Hardware Testing)

For tests requiring real SDR hardware:

```yaml
# In ci.yml:
hardware-tests:
  runs-on: [self-hosted, linux, sdr-hardware]
  steps:
    - name: Test with real SDRplay
      run: pytest tests/test_hardware.py
```

Setup:
```bash
# On your SDR-connected machine:
mkdir actions-runner && cd actions-runner
curl -o actions-runner-linux-x64-2.311.0.tar.gz -L https://github.com/actions/runner/releases/download/v2.311.0/actions-runner-linux-x64-2.311.0.tar.gz
tar xzf ./actions-runner-linux-x64-2.311.0.tar.gz
./config.sh --url https://github.com/mattcarp/RF-Digital-Forensics-Toolkit --token <YOUR_TOKEN>
./run.sh
```

### Matrix Testing with Hardware Configs

```yaml
strategy:
  matrix:
    python-version: ['3.10', '3.11', '3.12']
    sdr-type: ['sdrplay', 'hackrf', 'rtlsdr']
```

### Parallel Test Execution

```bash
# Install pytest-xdist
pip install pytest-xdist

# Update pytest.ini:
addopts = -n auto  # Auto-detect CPU cores
```

---

## Maintenance

### Weekly Tasks
- [ ] Review and merge Dependabot PRs
- [ ] Check security scan results
- [ ] Review failing workflows

### Monthly Tasks
- [ ] Update workflow action versions
- [ ] Review and archive old artifacts
- [ ] Check for new security scanning tools

### Quarterly Tasks
- [ ] Audit secrets and rotate if needed
- [ ] Review branch protection rules
- [ ] Update CI/CD documentation

---

## Cost Analysis

### Free Tier Usage (Public Repo)
- ✅ Unlimited Actions minutes
- ✅ Unlimited Dependabot
- ✅ Unlimited CodeQL scanning
- ✅ Unlimited artifact storage (limited retention)

### Free Tier Usage (Private Repo)
- 2,000 Actions minutes/month
- Unlimited Dependabot
- Unlimited CodeQL (with GitHub Advanced Security)
- 500 MB artifact storage

### Estimated Monthly Usage (Private Repo)

| Workflow | Frequency | Time/Run | Monthly Minutes |
|----------|-----------|----------|-----------------|
| CI | 20 PRs | 8 min | 160 |
| Security | Daily + PRs | 10 min | 500 |
| AI Review | 20 PRs | 5 min | 100 |
| Auto-fix | 20 PRs | 3 min | 60 |
| **Total** | | | **820 minutes** |

**Well within free tier!** 🎉

---

## Next Steps

1. ✅ Complete quick setup (above)
2. ✅ Create test PR to verify
3. ✅ Add optional secrets for enhanced features
4. ✅ Configure branch protection
5. ✅ Integrate with your development workflow
6. ✅ Monitor first few CI runs
7. ✅ Iterate and customize to your needs

---

## Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [pytest Documentation](https://docs.pytest.org/)
- [Dependabot Configuration](https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file)
- [CodeQL Queries](https://codeql.github.com/docs/)
- [Workflow Syntax](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions)

---

**Questions or issues?** Open a GitHub issue or discussion!

**Want to contribute?** PRs for CI/CD improvements are always welcome!
