# LLMux-Lite Privacy Policy & PII Detection

## Overview

LLMux-Lite includes built-in privacy protection to prevent sensitive personal information (PII) from being inadvertently sent to cloud AI providers.

## Detected PII Types

### Critical Severity (Auto-block cloud routing)
| Type | Pattern Example | Action |
|------|-----------------|--------|
| SSN | 123-45-6789 | Block cloud, route local |
| Credit Card | 4111-1111-1111-1111 | Block cloud, route local |
| API Key | sk_live_abc123... | Block cloud, route local |
| AWS Key | AKIAIOSFODNN7... | Block cloud, route local |

### High Severity (Warning + recommend local)
| Type | Pattern Example | Action |
|------|-----------------|--------|
| Passport | AB1234567 | Warn, recommend local |
| Bank Account | (with context) | Warn, recommend local |

### Medium Severity (Optional redaction)
| Type | Pattern Example | Action |
|------|-----------------|--------|
| Email | user@example.com | Optional redact |
| Phone | +1-555-123-4567 | Optional redact |

### Low Severity (Info only)
| Type | Pattern Example | Action |
|------|-----------------|--------|
| IP Address | 192.168.1.1 | Info only |

## Routing Recommendations

Based on detected PII, LLMux-Lite provides routing recommendations:

| Detection | Recommendation | Safe Providers |
|-----------|---------------|----------------|
| No PII | `route_any` | Claude, Gemini, Ollama |
| Critical PII | `route_local_only` | Ollama only |
| High PII | `route_local_preferred` | Ollama recommended |
| Medium/Low | `redact_and_route` | Any (after redaction) |

## Redaction

LLMux-Lite can automatically redact detected PII:

**Before:**
```
My credit card 4111-2222-3333-4444 was charged incorrectly
```

**After:**
```
My credit card [CREDIT_CARD:41**********44] was charged incorrectly
```

## Usage

### Check for PII
```bash
python privacy.py --content "My SSN is 123-45-6789"
```

### Check and Redact
```bash
python privacy.py --content "..." --redact
```

### Full Analysis with Privacy
```bash
python analyze.py --prompt "..." --redact
```

## Disabling PII Detection

**Not recommended**, but if needed:

```bash
export LLMUX_DISABLE_PII_CHECK=true
```

Or use `--skip-pii` flag (when implemented).

## Data Handling

- **No data storage**: LLMux-Lite does not store or log your prompts
- **Local processing**: All PII detection runs locally
- **No telemetry**: No data is sent to LLMux-Lite servers
- **Open source**: Audit the code yourself

## Compliance Notes

LLMux-Lite privacy features help with:
- GDPR compliance (data minimization)
- HIPAA considerations (PHI protection)
- PCI-DSS (credit card data)
- SOC 2 (data security)

**Disclaimer**: LLMux-Lite is a tool to assist with privacy, not a guarantee. Always review sensitive data handling with your compliance team.
