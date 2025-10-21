# CI/CD Pipeline Documentation

## Overview

This directory contains a comprehensive, state-of-the-art CI/CD pipeline for the RF Digital Forensics Toolkit, designed specifically for AI-assisted development workflows in 2025.

## Workflow Files

### 1. `ci.yml` - Main CI Pipeline

**Triggers:** PR, Push to main/develop, Manual dispatch

**Stages:**

1. **Code Quality & Linting**
   - Black formatting check
   - Ruff linting
   - mypy type checking
   - Bandit security scanning

2. **Secret Scanning**
   - TruffleHog detection (verified secrets only)

3. **Dependency Security**
   - pip-audit vulnerability scanning
   - JSON reports generated

4. **Comprehensive Testing**
   - Matrix testing: Python 3.10, 3.11, 3.12
   - pytest with coverage reporting
   - Codecov integration
   - Hardware mocking for CI environment

5. **Build Validation**
   - Import checks
   - API server startup test

6. **Status Summary**
   - Aggregated results
   - Clear pass/fail indicators

**Artifacts Generated:**
- Bandit security report (JSON)
- pip-audit vulnerability report (JSON)
- Test results (XML)
- Coverage reports (HTML, XML)

### 2. `security.yml` - Advanced Security Scanning

**Triggers:** Daily at 2 AM UTC, PR to main, Manual dispatch

**Scans:**

1. **Semgrep SAST**
   - Advanced static analysis
   - Custom security patterns
   - JSON reporting

2. **CodeQL Analysis**
   - GitHub's advanced security
   - Security and quality queries
   - Results in Security tab

3. **Snyk Vulnerability Scan**
   - Comprehensive dependency analysis
   - Auto-fix suggestions
   - SARIF output

4. **Safety Check**
   - Python-specific vulnerability database
   - JSON reporting

5. **Trivy Scanner**
   - Filesystem and container scanning
   - CRITICAL, HIGH, MEDIUM severity
   - SARIF for GitHub Security

6. **License Compliance**
   - pip-licenses scanning
   - JSON and Markdown reports

7. **SBOM Generation**
   - CycloneDX format
   - JSON and XML outputs
   - 90-day retention

**Security Reports Location:**
- GitHub Security tab (SARIF uploads)
- Workflow artifacts (detailed JSON/Markdown)

### 3. `ai-review.yml` - AI-Powered Code Review

**Triggers:** PR open/sync/reopen

**AI Features:**

1. **CodeRabbit AI Review**
   - OpenAI-powered PR reviews
   - Line-by-line suggestions
   - Ignores docs/configs

2. **Test Coverage Analysis**
   - Detects missing test files
   - Suggests test creation
   - Auto-comments on PR

3. **Complexity Analysis**
   - Radon cyclomatic complexity
   - Maintainability index
   - Xenon complexity gates

4. **Performance Benchmarks**
   - pytest-benchmark integration
   - Regression detection

5. **Documentation Quality**
   - interrogate docstring coverage
   - pydocstyle compliance

**Auto-Labeling:**
- `needs-tests` - Missing test coverage
- `high-complexity` - Complexity issues
- `needs-documentation` - Doc coverage low

### 4. `auto-fix.yml` - Automated Issue Fixing

**Triggers:** PR open/sync, Manual dispatch

**Auto-Fixes:**

1. **Code Formatting**
   - Black formatter
   - isort (import sorting)
   - Ruff auto-fixes
   - Auto-commits to PR branch

2. **Security Improvements**
   - Pattern-based secret removal
   - Environment variable suggestions

3. **Requirements Sync**
   - pip-tools validation
   - Consistency checks

4. **Type Hints**
   - MonkeyType analysis
   - Missing hints report

**Safety:**
- Only runs on same-repo PRs (not forks)
- Auto-commits with bot credentials
- Notifies PR author to pull changes

### 5. `dependabot.yml` - Dependency Updates

**Schedule:** Weekly on Mondays at 3 AM

**Ecosystems:**
- Python (pip)
- GitHub Actions
- Docker (if added)

**Grouping:**
- Development dependencies (minor/patch)
- Security updates (prioritized)

**Settings:**
- Max 10 open PRs
- Auto-labels PRs
- Scoped commit messages

## Setup Requirements

### Required Secrets

Add these to your GitHub repository secrets:

```bash
# Optional but recommended
SNYK_TOKEN          # From snyk.io
OPENAI_API_KEY      # For CodeRabbit AI reviews
CODECOV_TOKEN       # For coverage tracking
```

### Required Repository Settings

1. **Enable GitHub Actions:**
   - Settings → Actions → Allow all actions

2. **Enable Security Features:**
   - Settings → Security → Enable Dependabot alerts
   - Enable Dependabot security updates
   - Enable Code scanning (CodeQL)

3. **Branch Protection (Recommended):**
   - Require status checks to pass:
     - `Code Quality & Linting`
     - `Test Suite`
     - `Secret Detection`
   - Require pull request reviews: 1
   - Dismiss stale reviews on new commits

### Permissions Configuration

Workflows use minimal required permissions:
- `contents: read` - Clone repository
- `pull-requests: write` - Comment on PRs
- `security-events: write` - Upload security results

## Usage Guide

### For Pull Requests

1. **Create PR:**
   ```bash
   git checkout -b feature/your-feature
   # Make changes
   git push -u origin feature/your-feature
   # Create PR on GitHub
   ```

2. **Automated Checks:**
   - CI pipeline runs automatically
   - Auto-fix applies formatting (if enabled)
   - AI review comments appear
   - Security scans complete

3. **Review Results:**
   - Check GitHub PR status checks
   - Review AI comments
   - Download artifacts for details
   - Fix any blocking issues

4. **Approval Gate:**
   - All required checks must pass
   - Manual review by human (you!)
   - Merge when satisfied

### For Manual Scans

Run workflows manually via GitHub UI:
1. Actions tab → Select workflow
2. "Run workflow" button
3. Choose branch
4. Click "Run workflow"

### Local Pre-Commit Checks

Run checks locally before pushing:

```bash
# Install pre-commit dependencies
pip install black ruff mypy bandit pytest pytest-cov

# Run formatters
black src/ tests/ *.py
ruff check --fix src/ tests/ *.py

# Run type checker
mypy src/

# Run security scan
bandit -r src/

# Run tests with coverage
pytest tests/ --cov=src/ --cov-report=term
```

## Artifact Downloads

All workflows generate detailed reports:

1. **Navigate to:** Actions → Select workflow run
2. **Scroll to:** Artifacts section at bottom
3. **Download:** Click artifact name

**Available Artifacts:**
- `bandit-security-report` - Bandit SAST results
- `pip-audit-report` - Dependency vulnerabilities
- `test-results-py*` - Test outputs and coverage
- `semgrep-results` - Semgrep SAST findings
- `safety-report` - Safety vulnerability scan
- `trivy-report` - Trivy security scan
- `license-report` - License compliance
- `sbom` - Software Bill of Materials
- `complexity-report` - Code complexity analysis
- `documentation-report` - Docstring coverage

## Integration with AI Development

This pipeline is optimized for AI-assisted development:

### Fast Feedback Loop

```
Claude Code → Write code → Push → CI feedback → Auto-fix → Review → Merge
```

### AI Agent Workflow

1. **Claude generates code** based on requirements
2. **Push to PR branch** triggers all checks
3. **Auto-fix workflow** corrects formatting
4. **AI review** provides suggestions
5. **Security scans** catch issues
6. **Human review** final approval
7. **Merge** with confidence

### Benefits

- **Catch bugs before human review** - AI + tests filter obvious issues
- **Automated formatting** - No manual style fixes needed
- **Security by default** - Multiple layers of scanning
- **Coverage tracking** - Ensure tests are comprehensive
- **Fast iteration** - Immediate feedback on changes

## Troubleshooting

### Tests Failing in CI but Pass Locally

- Check Python version mismatch
- Verify all dependencies in `requirements*.txt`
- Review hardware mocking (`MOCK_HARDWARE=true`)
- Check for filesystem path differences

### Secret Scanner False Positives

- Add patterns to `.gitignore` for test fixtures
- Use TruffleHog `--only-verified` to reduce noise
- Configure allowed patterns in workflow

### Auto-Fix Not Working

- Verify PR is from same repository (not fork)
- Check GitHub token permissions
- Review auto-fix workflow logs
- Ensure branch is not protected from bot commits

### CodeQL / Snyk Failing

- Add required secrets to repository
- Check if free tier limits exceeded
- Review specific security findings
- Consider using alternative tools

## Maintenance

### Weekly Tasks

- Review Dependabot PRs
- Check security scan results
- Update failing dependencies

### Monthly Tasks

- Review artifact retention (clean old reports)
- Update workflow versions
- Check for new security tools

### As Needed

- Add custom Semgrep rules for RF-specific security
- Update test coverage thresholds
- Adjust complexity gates based on project maturity

## Best Practices

1. **Commit Often** - Small commits pass CI faster
2. **Test Locally** - Run formatters before pushing
3. **Review AI Suggestions** - AI is helpful but not perfect
4. **Fix Security Issues Promptly** - Don't ignore warnings
5. **Keep Dependencies Updated** - Merge Dependabot PRs
6. **Monitor Coverage** - Aim for 80%+ test coverage
7. **Document Changes** - Update docstrings for new code

## Performance Optimization

- **Caching:** Pip dependencies cached per workflow
- **Parallel Jobs:** Security scans run concurrently
- **Conditional Runs:** Some jobs only on specific events
- **Artifact Retention:** 30 days for reports, 90 for compliance

## Future Enhancements

Potential additions:

- [ ] Docker image builds and scanning
- [ ] Kubernetes manifest validation
- [ ] Performance regression testing
- [ ] Load testing for API endpoints
- [ ] RF signal processing benchmarks
- [ ] Hardware integration tests (on self-hosted runner)
- [ ] Deployment automation
- [ ] Slack/Discord notifications

## Resources

- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Dependabot Configuration](https://docs.github.com/en/code-security/dependabot)
- [CodeQL](https://codeql.github.com/)
- [Snyk](https://docs.snyk.io/)
- [Trivy](https://aquasecurity.github.io/trivy/)
- [Semgrep](https://semgrep.dev/docs/)

---

**Questions?** Open an issue or contact the maintainers.

**Contributing?** All workflow improvements welcome via PR!
