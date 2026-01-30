# LLMux-Lite

> **Zero-Dependency Multi-Provider Routing for Google Antigravity IDE**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Antigravity Skill](https://img.shields.io/badge/Antigravity-Skill-blue)](https://antigravity.codes)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-green)](/)

LLMux-Lite is an Antigravity Skill that intelligently routes your prompts to the optimal AI provider. **No server required, zero configuration, instant setup.**

## Features

- **Smart Routing**: Automatically selects Claude, Gemini, or Ollama based on task type
- **Privacy Protection**: Detects PII and routes sensitive data to local models
- **Cost Optimization**: Routes simple tasks to fast models, complex to powerful
- **Zero Dependencies**: Pure Python, no external packages required
- **Instant Setup**: Copy folder, start using

## Quick Start

### Installation (30 seconds)

```bash
# Clone the skill
git clone https://github.com/neuralinsights/llmux-lite.git

# Copy to Antigravity skills directory
cp -r llmux-lite/llmux-skill ~/.gemini/antigravity/skills/llmux
```

**That's it!** The skill is now available in Antigravity.

### Usage in Antigravity

Just mention LLMux-Lite triggers in your prompt:

```
"Smart route this: Write a Python function to parse JSON"
→ LLMux-Lite routes to Claude (best for code)

"Check privacy: My SSN is 123-45-6789, help me file taxes"
→ LLMux-Lite detects PII, routes to local Ollama

"Which model should I use for translating to Spanish?"
→ LLMux-Lite recommends Gemini (best for translation)
```

### Command Line Usage

```bash
# Smart routing
python scripts/route.py --prompt "Write Python code"

# Privacy check
python scripts/privacy.py --content "My email is test@example.com"

# Full analysis
python scripts/analyze.py --prompt "Analyze this codebase" --json
```

## How It Works

```
┌─────────────────────────────────────────────────────┐
│                   Your Prompt                        │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│             LLMux-Lite Analysis                      │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │ Task Type   │ │ PII Check   │ │ Complexity  │   │
│  │ Detection   │ │             │ │ Scoring     │   │
│  └─────────────┘ └─────────────┘ └─────────────┘   │
└─────────────────────┬───────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        ▼             ▼             ▼
   ┌─────────┐   ┌─────────┐   ┌─────────┐
   │ Claude  │   │ Gemini  │   │ Ollama  │
   │ (Code)  │   │(Creative)│  │(Privacy)│
   └─────────┘   └─────────┘   └─────────┘
```

## Routing Logic

| Task Type | Detected By | Routes To |
|-----------|-------------|-----------|
| Code | `function`, `debug`, `python` | Claude |
| Creative | `write`, `story`, `poem` | Gemini |
| Math | `calculate`, `equation` | Claude |
| Translation | `translate`, `spanish` | Gemini |
| **Has PII** | SSN, credit card, etc. | **Ollama (local)** |

## Privacy Protection

LLMux-Lite detects and protects:

| PII Type | Example | Action |
|----------|---------|--------|
| SSN | 123-45-6789 | Block cloud routing |
| Credit Card | 4111-xxxx-xxxx-1111 | Block cloud routing |
| API Keys | sk_live_xxx | Block cloud routing |
| Email | user@example.com | Warn (optional redact) |
| Phone | +1-555-123-4567 | Warn (optional redact) |

## Project Structure

```
llmux-skill/
├── SKILL.md              # Antigravity skill definition
├── scripts/
│   ├── route.py          # Smart routing logic
│   ├── privacy.py        # PII detection
│   ├── complexity.py     # Task complexity scoring
│   ├── analyze.py        # Full analysis (combines all)
│   └── handoff.py        # Multi-model context handoff
└── references/
    ├── routing-guide.md  # Routing documentation
    └── privacy-policy.md # Privacy documentation
```

## Configuration

### Environment Variables (Optional)

```bash
# Force all requests to local Ollama
export LLMUX_FORCE_LOCAL=true

# Default provider override
export LLMUX_DEFAULT_PROVIDER=gemini

# Disable PII detection (not recommended)
export LLMUX_DISABLE_PII_CHECK=true
```

## Comparison: LLMux-Lite vs Full LLMux Server

| Feature | LLMux-Lite (This) | Full Server |
|---------|-------------------|-------------|
| Setup Time | 30 seconds | 5 minutes |
| Dependencies | Zero | Node.js + npm |
| Semantic Cache | ❌ | ✅ |
| A/B Testing | ❌ | ✅ |
| Real-time Dashboard | ❌ | ✅ |
| Auto Failover | ❌ | ✅ |
| Privacy Detection | ✅ | ✅ |
| Smart Routing | ✅ (rules) | ✅ (AI) |
| Multi-Model Handoff | ✅ | ✅ |

**Need advanced features?** Deploy the full [LLMux server](https://github.com/neuralinsights/llmux).

## Requirements

- Python 3.9+
- Google Antigravity IDE
- (Optional) Ollama for local privacy routing

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Links

- [Antigravity Codes](https://antigravity.codes) - Skill marketplace
- [LLMux Server](https://github.com/neuralinsights/llmux) - Full server version
- [Documentation](./llmux-skill/references/) - Detailed guides

---

**Made with ❤️ for the Antigravity community**
