# LLMux-Lite Routing Guide

## Provider Strengths Overview

### Claude (Anthropic)
- **Best For**: Code generation, debugging, code review, reasoning, analysis
- **Models**:
  - `claude-opus-4-5`: Most powerful, best for complex tasks
  - `claude-sonnet-4`: Balanced performance/cost
  - `claude-haiku-4`: Fast, cost-efficient
- **Strengths**: Superior code understanding, strong reasoning, safety-focused

### Gemini (Google)
- **Best For**: Creative writing, translation, multimodal tasks
- **Models**:
  - `gemini-3-pro`: Most capable
  - `gemini-3-flash`: Fast and efficient
- **Strengths**: Large context window (1M tokens), multilingual, multimodal

### Ollama (Local)
- **Best For**: Privacy-sensitive data, offline use, unlimited queries
- **Models**:
  - `qwen3:14b`: Best local reasoning
  - `qwen2.5:0.5b`: Fast local inference
- **Strengths**: 100% private, no API costs, works offline

## Task Type Detection

LLMux-Lite automatically detects task types based on prompt patterns:

| Task Type | Detection Keywords | Primary Provider |
|-----------|-------------------|------------------|
| CODE | function, class, debug, python, javascript | Claude |
| CREATIVE | write, story, poem, compose, draft | Gemini |
| MATH | calculate, solve, equation, formula | Claude |
| ANALYSIS | analyze, compare, explain, evaluate | Claude |
| TRANSLATION | translate, spanish, french, chinese | Gemini |
| GENERAL | (default) | Claude |

## Routing Decision Flow

```
1. Detect Task Type (pattern matching)
        ↓
2. Check PII (privacy scan)
        ↓
   Has PII? → Route to Ollama
        ↓
3. Score Complexity
        ↓
4. Select Provider based on Task + Complexity
        ↓
5. Select Model based on Complexity
```

## Override Routing

### Force Local (Privacy Mode)
```bash
python analyze.py --prompt "..." --local
```

### Specify Provider
```bash
python analyze.py --prompt "..." --provider gemini
```

## Cost Optimization Tips

1. **Simple queries** → Use Haiku/Flash (10x cheaper)
2. **Repeated queries** → Consider caching (LLMux-Lite server)
3. **Sensitive data** → Use Ollama (free, unlimited)
4. **Long context** → Use Gemini (1M token window)
