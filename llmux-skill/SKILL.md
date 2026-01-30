---
name: "LLMux-Lite"
description: "Zero-dependency multi-provider routing with privacy protection and smart model selection. Instant setup, no server required."
author: "LLMux Team"
version: "1.0.0"
license: "MIT"
tags: ["llm", "gateway", "routing", "privacy", "multi-provider", "claude", "gemini", "ollama"]
triggers:
  - "smart route"
  - "llmux"
  - "route to best model"
  - "check privacy"
  - "check pii"
  - "detect sensitive"
  - "which model"
  - "select provider"
---

# LLMux-Lite

Zero-dependency multi-provider LLM routing for Antigravity. Automatically selects the optimal model based on task type, protects sensitive data with PII detection, and routes privacy-critical requests to local models.

## Purpose

LLMux-Lite solves three critical problems in AI-assisted development:

1. **Model Selection Fatigue**: Stop guessing which model works best for your task
2. **Privacy Leaks**: Prevent sensitive data from being sent to cloud providers
3. **Cost Optimization**: Route simple tasks to fast models, complex tasks to powerful ones

## When to Use

- **Code Generation**: "Write a Python function..." → Routes to Claude (best for code)
- **Creative Writing**: "Write a poem about..." → Routes to Gemini (best for creative)
- **Math/Reasoning**: "Calculate the integral..." → Routes to Claude (best for reasoning)
- **Sensitive Data**: "My SSN is 123-45-6789..." → Routes to local Ollama (privacy)
- **Quick Tasks**: "Fix this typo..." → Routes to fast model (cost optimization)

## Capabilities

### 1. Smart Routing (Zero Config)

Analyzes your prompt and automatically selects the best provider:

| Task Type | Primary Provider | Fallback | Why |
|-----------|-----------------|----------|-----|
| Code | Claude | Gemini | Superior code understanding |
| Creative | Gemini | Claude | Better creative generation |
| Math | Claude | Gemini | Stronger reasoning |
| Analysis | Claude | Gemini | Deep comprehension |
| Translation | Gemini | Claude | Multilingual strength |
| General | Claude | Gemini | Balanced performance |

### 2. Privacy Protection (PII Detection)

Automatically detects sensitive data patterns:

- **SSN**: `123-45-6789`
- **Credit Cards**: `4111-1111-1111-1111`
- **Emails**: `user@example.com`
- **Phone Numbers**: `+1-555-123-4567`
- **IP Addresses**: `192.168.1.1`

When PII is detected:
- Warns you before sending to cloud providers
- Recommends routing to local Ollama
- Optionally redacts sensitive data

### 3. Task Complexity Scoring

Estimates task complexity to optimize cost:

| Complexity | Characteristics | Recommended Model |
|------------|-----------------|-------------------|
| Simple | Short prompt, single task, common pattern | Fast model (Haiku/Flash) |
| Medium | Multi-step, some context needed | Balanced model (Sonnet) |
| Complex | Long context, reasoning, code review | Powerful model (Opus) |

## Examples

### Example 1: Code Generation
```
User: "Write a Python function to parse JSON and handle errors gracefully"

LLMux Analysis:
- Task Type: CODE (detected: "function", "Python")
- Complexity: MEDIUM (multi-step, error handling)
- PII: None detected
- Recommendation: Claude Sonnet 4
```

### Example 2: Privacy-Sensitive Request
```
User: "My credit card 4111-2222-3333-4444 was charged incorrectly, help me draft a complaint"

LLMux Analysis:
- Task Type: CREATIVE (letter drafting)
- Complexity: SIMPLE
- PII: CREDIT_CARD detected!
- Recommendation: Route to LOCAL Ollama
- Action: Redact card number before cloud routing
```

### Example 3: Complex Analysis
```
User: "Analyze this 500-line codebase and suggest architectural improvements"

LLMux Analysis:
- Task Type: CODE + ANALYSIS
- Complexity: COMPLEX (large context, reasoning required)
- PII: None detected
- Recommendation: Claude Opus 4.5
```

## How It Works

```
┌─────────────────────────────────────────────────────┐
│                   Your Prompt                        │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│              LLMux Skill Analysis                    │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │ Task Type   │ │ PII Check   │ │ Complexity  │   │
│  │ Detection   │ │             │ │ Scoring     │   │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘   │
│         │               │               │           │
│         └───────────────┼───────────────┘           │
│                         │                           │
│                         ▼                           │
│              ┌─────────────────────┐                │
│              │  Routing Decision   │                │
│              └─────────────────────┘                │
└─────────────────────┬───────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        │             │             │
        ▼             ▼             ▼
   ┌─────────┐   ┌─────────┐   ┌─────────┐
   │ Claude  │   │ Gemini  │   │ Ollama  │
   │ (Cloud) │   │ (Cloud) │   │ (Local) │
   └─────────┘   └─────────┘   └─────────┘
```

## Configuration

### Default Provider Weights

```yaml
providers:
  claude:
    weight: 50
    strengths: [code, reasoning, analysis]
    models: [claude-opus-4-5, claude-sonnet-4, claude-haiku-4]
  gemini:
    weight: 30
    strengths: [creative, translation, multimodal]
    models: [gemini-3-pro, gemini-3-flash]
  ollama:
    weight: 20
    strengths: [privacy, offline, unlimited]
    models: [qwen3:14b, llama3:8b]
```

### Environment Variables (Optional)

```bash
# Override default provider
export LLMUX_DEFAULT_PROVIDER=claude

# Force local routing for all requests
export LLMUX_FORCE_LOCAL=true

# Disable PII detection (not recommended)
export LLMUX_DISABLE_PII_CHECK=false
```

## Scripts

This skill includes the following scripts in the `scripts/` directory:

| Script | Purpose | Usage |
|--------|---------|-------|
| `route.py` | Smart routing decision | Returns optimal provider for a prompt |
| `privacy.py` | PII detection | Scans text for sensitive data |
| `complexity.py` | Task complexity scoring | Estimates simple/medium/complex |
| `analyze.py` | Full analysis | Combines all checks, returns recommendation |
| `handoff.py` | Multi-model context handoff | Efficient context sharing between models |

### Multi-Model Handoff Protocol

When switching between models (e.g., Claude → Gemini), context needs to be transferred efficiently without wasting tokens. The `handoff.py` script implements a **Progressive Summarization** pattern:

```
┌─────────────────────────────────────────────────────────┐
│                 Progressive Context                      │
│  ┌───────────────────────────────────────────────────┐  │
│  │ Rolling Summary (compressed older turns)          │  │
│  │ "User wanted JSON parser → Claude wrote func →    │  │
│  │  added error handling → now needs type hints"     │  │
│  └───────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────┐  │
│  │ Recent Turns (last 4, uncompressed)               │  │
│  │ 👤 Add type hints to the function                 │  │
│  │ 🤖 Here's the typed version: ...                  │  │
│  └───────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────┐  │
│  │ Key Decisions & Artifacts                         │  │
│  │ - Decided to use dataclasses                      │  │
│  │ - Generated 2 code blocks                         │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

**Key Benefits:**
- **85% Token Reduction**: Instead of sending 10,000 tokens, sends ~1,500 tokens
- **Context Preservation**: Key decisions, artifacts, and errors are tracked
- **Auto-Compression**: When context exceeds threshold, older turns are summarized

**Usage Example:**
```python
from handoff import SessionManager

session = SessionManager()
session.add_turn("user", "Write Python code")
session.add_turn("assistant", "Here's the code...")

# When switching models
handoff = session.create_handoff("claude", "gemini")
print(handoff.to_prompt())  # Structured handoff message
```

## Limitations

- **No Real-Time Learning**: Routing rules are static (rule-based, not ML)
- **No Caching**: Responses are not cached (use LLMux server for caching)
- **No Failover**: If a provider fails, manual retry needed
- **Local Ollama Required**: For privacy routing, Ollama must be installed

## Upgrade Path

For advanced features (semantic caching, A/B testing, self-optimization), deploy the full LLMux server:

```bash
# Full LLMux server (optional)
git clone https://github.com/your-org/integrated-api
cd integrated-api
npm install && npm start
```

## Troubleshooting

### "Provider not available"
- Ensure CLI sessions are configured (`~/.claude/`, `~/.gemini/`)
- Check Ollama is running: `ollama serve`

### "PII detection too aggressive"
- Set `LLMUX_DISABLE_PII_CHECK=true` (not recommended)
- Or use `--skip-pii` flag in scripts

### "Wrong model selected"
- Override with explicit provider: `--provider claude`
- Or adjust weights in configuration

## Contributing

Found a bug or have a suggestion? Open an issue at:
https://github.com/your-org/llmux-antigravity

## License

MIT License - Use freely in personal and commercial projects.
