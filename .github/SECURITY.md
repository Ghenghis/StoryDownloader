# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability, please follow these steps:

### DO NOT

- ❌ Open a public GitHub issue for security vulnerabilities
- ❌ Discuss vulnerabilities in public channels
- ❌ Exploit vulnerabilities

### DO

1. **Email us directly** at: [Create a private security advisory](../../security/advisories/new)
2. **Include details:**
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

### Response Timeline

- **Initial Response:** Within 48 hours
- **Status Update:** Within 7 days
- **Resolution Target:** Within 30 days (depending on severity)

### What to Expect

1. **Acknowledgment** - We'll confirm receipt of your report
2. **Investigation** - Our team will investigate the issue
3. **Updates** - We'll keep you informed of our progress
4. **Resolution** - We'll notify you when the issue is fixed
5. **Credit** - With your permission, we'll credit you in the release notes

## Security Best Practices

### For Users

- Keep your dependencies updated
- Use environment variables for API keys (never commit them)
- Review the `.env.local.example` for proper configuration
- Use strong, unique API keys

### API Key Security

```bash
# NEVER commit API keys
# Use .env.local (gitignored)
OPENAI_API_KEY=your-key-here
ANTHROPIC_API_KEY=your-key-here
```

### Secure Configuration

1. Keep `.env.local` in `.gitignore`
2. Use GitHub Secrets for CI/CD
3. Rotate API keys periodically
4. Use minimum required permissions

## Dependency Security

We use:
- **Dependabot** for automated dependency updates
- **Safety** for Python vulnerability scanning
- **Bandit** for security linting

## Contact

For security concerns, use GitHub's private vulnerability reporting:
[Report a vulnerability](../../security/advisories/new)
