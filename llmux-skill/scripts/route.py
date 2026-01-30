#!/usr/bin/env python3
"""
LLMux Smart Router - Zero Dependency Version
Analyzes prompts and returns optimal provider recommendation.

Usage:
    echo '{"prompt": "Write Python code"}' | python route.py
    python route.py --prompt "Write Python code"
    python route.py --interactive
"""

import json
import re
import sys
import argparse
from typing import Dict, List, Tuple
from logger import setup_logger

# 设置日志
logger = setup_logger(__name__)

# =============================================================================
# TASK TYPE DETECTION (Rule-based, no ML dependencies)
# =============================================================================

TASK_PATTERNS: Dict[str, List[str]] = {
    'code': [
        r'\b(code|function|class|method|debug|refactor|implement|programming)\b',
        r'\b(python|javascript|typescript|java|rust|go|c\+\+|swift|kotlin)\b',
        r'\b(api|endpoint|database|sql|query|algorithm|data structure)\b',
        r'\b(bug|fix|error|exception|stack trace|compile|build)\b',
        r'\b(git|commit|merge|branch|pull request|pr|ci|cd)\b',
    ],
    'creative': [
        r'\b(write|compose|create|draft|generate)\b.{0,20}\b(story|poem|song|essay|article|email|letter|message)\b',
        r'\b(creative|imaginative|artistic|literary)\b',
        r'\b(novel|fiction|narrative|plot|character)\b',
        r'\b(blog|content|copy|marketing|slogan)\b',
        r'\b(draft|compose)\b.{0,10}\b(an?\s+)?(email|letter|message|response|reply)\b',
    ],
    'math': [
        r'\b(calculate|compute|solve|evaluate)\b',
        r'\b(equation|formula|integral|derivative|algebra)\b',
        r'\b(math|mathematics|arithmetic|geometry|calculus)\b',
        r'\b(probability|statistics|regression|correlation)\b',
        r'\b(\d+\s*[\+\-\*\/\^]\s*\d+)',  # Simple math expressions
    ],
    'analysis': [
        r'\b(analyze|analyse|review|evaluate|assess)\b',
        r'\b(compare|contrast|difference|similarity)\b',
        r'\b(explain|describe|elaborate|clarify)\b',
        r'\b(research|investigate|study|examine)\b',
        r'\b(pros|cons|advantages|disadvantages|tradeoff)\b',
        r'\bevaluate\b.{0,20}\b(security|performance|quality|risk)\b',
    ],
    'translation': [
        r'\b(translate|translation|convert)\b.{0,20}\b(to|into|from)\b',
        r'\b(spanish|french|german|chinese|japanese|korean|arabic)\b',
        r'\b(language|multilingual|localize|i18n)\b',
    ],
}

# Provider strengths mapping
PROVIDER_STRENGTHS: Dict[str, Dict[str, any]] = {
    'claude': {
        'strengths': ['code', 'math', 'analysis'],
        'weight': 50,
        'models': {
            'powerful': 'claude-opus-4-5',
            'balanced': 'claude-sonnet-4',
            'fast': 'claude-haiku-4',
        },
    },
    'gemini': {
        'strengths': ['creative', 'translation'],
        'weight': 30,
        'models': {
            'powerful': 'gemini-3-pro',
            'balanced': 'gemini-3-flash',
            'fast': 'gemini-3-flash',
        },
    },
    'ollama': {
        'strengths': ['privacy', 'offline'],
        'weight': 20,
        'models': {
            'powerful': 'qwen3:14b',
            'balanced': 'qwen3:14b',
            'fast': 'qwen2.5:0.5b',
        },
    },
}


def detect_task_type(prompt: str) -> Tuple[str, float]:
    """
    Detect the primary task type from the prompt.
    Returns (task_type, confidence_score).
    """
    logger.debug(f"Detecting task type for prompt: {prompt[:50]}...")
    prompt_lower = prompt.lower()
    scores: Dict[str, int] = {task: 0 for task in TASK_PATTERNS}

    for task, patterns in TASK_PATTERNS.items():
        for pattern in patterns:
            matches = re.findall(pattern, prompt_lower, re.IGNORECASE)
            scores[task] += len(matches)

    # Find the task with highest score
    max_score = max(scores.values())
    if max_score == 0:
        logger.debug("No specific task type detected, defaulting to 'general'")
        return ('general', 0.5)

    best_task = max(scores, key=scores.get)
    confidence = min(1.0, max_score / 5.0)  # Normalize to 0-1
    
    logger.info(f"Task type detected: {best_task} (confidence: {confidence:.2f})")
    return (best_task, confidence)


def select_provider(task_type: str, force_local: bool = False) -> str:
    """
    Select the best provider for a given task type.
    """
    if force_local:
        return 'ollama'

    # Find provider with this task in strengths
    for provider, config in PROVIDER_STRENGTHS.items():
        if task_type in config['strengths']:
            return provider

    # Default fallback based on weights
    return 'claude'


def select_model(provider: str, complexity: str = 'balanced') -> str:
    """
    Select the appropriate model based on complexity.
    complexity: 'fast', 'balanced', 'powerful'
    """
    if provider not in PROVIDER_STRENGTHS:
        return 'claude-sonnet-4'

    models = PROVIDER_STRENGTHS[provider]['models']
    return models.get(complexity, models['balanced'])


def analyze_prompt(prompt: str, force_local: bool = False) -> Dict:
    """
    Full analysis of a prompt, returning routing recommendation.
    """
    task_type, confidence = detect_task_type(prompt)
    provider = select_provider(task_type, force_local)

    # Simple complexity heuristic
    word_count = len(prompt.split())
    if word_count < 20:
        complexity = 'fast'
    elif word_count < 100:
        complexity = 'balanced'
    else:
        complexity = 'powerful'

    model = select_model(provider, complexity)

    return {
        'task_type': task_type,
        'confidence': round(confidence, 2),
        'provider': provider,
        'model': model,
        'complexity': complexity,
        'word_count': word_count,
        'reasoning': f"Detected '{task_type}' task (confidence: {confidence:.0%}). "
                    f"Routing to {provider} ({model}) based on provider strengths.",
    }


def main():
    try:
        from utils import validate_prompt, handle_error
        
        parser = argparse.ArgumentParser(description='LLMux Smart Router')
        parser.add_argument('--prompt', '-p', type=str, help='Prompt to analyze')
        parser.add_argument('--local', '-l', action='store_true', help='Force local routing')
        parser.add_argument('--interactive', '-i', action='store_true', help='Interactive mode')
        parser.add_argument('--json', '-j', action='store_true', help='Output as JSON')
        args = parser.parse_args()

        # Get prompt from stdin, argument, or interactive
        if args.prompt:
            prompt = args.prompt
        elif not sys.stdin.isatty():
            # Read from stdin (piped input)
            input_data = sys.stdin.read().strip()
            try:
                data = json.loads(input_data)
                prompt = data.get('prompt', input_data)
            except json.JSONDecodeError:
                prompt = input_data
        elif args.interactive:
            print("LLMux Smart Router - Interactive Mode")
            print("Enter your prompt (Ctrl+D to finish):")
            prompt = sys.stdin.read().strip()
        else:
            parser.print_help()
            sys.exit(1)

        # 验证输入
        try:
            prompt = validate_prompt(prompt)
        except (ValueError, TypeError) as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

        # Analyze and output
        result = analyze_prompt(prompt, force_local=args.local)

        if args.json or not sys.stdout.isatty():
            print(json.dumps(result, indent=2))
        else:
            print(f"\n{'='*50}")
            print(f"LLMux Routing Decision")
            print(f"{'='*50}")
            print(f"Task Type:   {result['task_type'].upper()}")
            print(f"Confidence:  {result['confidence']:.0%}")
            print(f"Complexity:  {result['complexity']}")
            print(f"Provider:    {result['provider']}")
            print(f"Model:       {result['model']}")
            print(f"{'='*50}")
            print(f"Reasoning:   {result['reasoning']}")
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        handle_error(e)


if __name__ == '__main__':
    main()
