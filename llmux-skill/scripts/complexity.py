#!/usr/bin/env python3
"""
LLMux Complexity Scorer
Estimates task complexity to optimize model selection and cost.

Usage:
    echo '{"prompt": "Fix typo"}' | python complexity.py
    python complexity.py --prompt "Analyze this 500-line codebase"
"""

import json
import re
import sys
import argparse
from typing import Dict, List, Tuple

# =============================================================================
# COMPLEXITY INDICATORS
# =============================================================================

# Patterns that indicate higher complexity
COMPLEXITY_BOOSTERS = {
    # Multi-step tasks
    'multi_step': [
        r'\b(and then|after that|next|finally|first|second|third)\b',
        r'\b(step\s*\d|phase\s*\d)\b',
        r'\b(multiple|several|various|different)\b',
    ],
    # Deep reasoning required
    'reasoning': [
        r'\b(analyze|evaluate|compare|contrast|assess)\b',
        r'\b(why|how|explain|elaborate|justify)\b',
        r'\b(trade-?off|pros and cons|advantages|disadvantages)\b',
        r'\b(architecture|design|pattern|strategy)\b',
    ],
    # Code complexity indicators
    'code_complex': [
        r'\b(refactor|optimize|redesign|rewrite)\b',
        r'\b(entire|whole|full|complete)\s+(codebase|project|system)\b',
        r'\b(security|vulnerability|audit|review)\b',
        r'\b(performance|scalability|reliability)\b',
    ],
    # Long context needed
    'context_heavy': [
        r'\b(based on|considering|given|taking into account)\b',
        r'\b(previous|earlier|above|mentioned)\b',
        r'\b(context|background|history)\b',
    ],
}

# Patterns that indicate simpler tasks
SIMPLICITY_INDICATORS = {
    'quick_fix': [
        r'\b(fix|correct|change|update|replace)\s+(this|the|a)\s+\w+\b',
        r'\b(typo|spelling|grammar|formatting)\b',
        r'\b(rename|move|delete|remove)\b',
    ],
    'simple_query': [
        r'\b(what is|define|list|show|give me)\b',
        r'\b(example|sample|template|snippet)\b',
        r'\b(simple|basic|quick|short)\b',
    ],
    'single_task': [
        r'\b(just|only|simply|merely)\b',
        r'\b(one|single|a)\s+(function|method|class|file)\b',
    ],
}

# Model recommendations by complexity
MODEL_RECOMMENDATIONS = {
    'simple': {
        'claude': 'claude-haiku-4',
        'gemini': 'gemini-3-flash',
        'ollama': 'qwen2.5:0.5b',
        'description': 'Fast, cost-efficient model for simple tasks',
    },
    'medium': {
        'claude': 'claude-sonnet-4',
        'gemini': 'gemini-3-flash',
        'ollama': 'qwen3:14b',
        'description': 'Balanced model for typical development tasks',
    },
    'complex': {
        'claude': 'claude-opus-4-5',
        'gemini': 'gemini-3-pro',
        'ollama': 'qwen3:14b',
        'description': 'Powerful model for complex reasoning and analysis',
    },
}


def count_pattern_matches(text: str, patterns: List[str]) -> int:
    """Count total matches for a list of patterns."""
    count = 0
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        count += len(matches)
    return count


def calculate_complexity_score(prompt: str) -> Tuple[float, Dict]:
    """
    Calculate complexity score (0-1) with detailed breakdown.

    Returns:
        Tuple of (score, breakdown_dict)
    """
    text = prompt.lower()
    breakdown = {}

    # Base metrics
    word_count = len(prompt.split())
    char_count = len(prompt)
    sentence_count = len(re.findall(r'[.!?]+', prompt)) + 1

    breakdown['word_count'] = word_count
    breakdown['char_count'] = char_count
    breakdown['sentence_count'] = sentence_count

    # Length-based score (0-0.3)
    # 提取魔法数字为命名常量
    SIMPLE_TASK_MAX_WORDS = 10
    MEDIUM_TASK_MAX_WORDS = 30
    COMPLEX_TASK_MIN_WORDS = 80
    
    if word_count < SIMPLE_TASK_MAX_WORDS:
        length_score = 0.0
    elif word_count < MEDIUM_TASK_MAX_WORDS:
        length_score = 0.1
    elif word_count < COMPLEX_TASK_MIN_WORDS:
        length_score = 0.2
    else:
        length_score = 0.3
    breakdown['length_score'] = length_score

    # Complexity boosters (0-0.5)
    booster_score = 0.0
    booster_matches = {}
    for category, patterns in COMPLEXITY_BOOSTERS.items():
        matches = count_pattern_matches(text, patterns)
        booster_matches[category] = matches
        # 增加权重以更好地识别复杂任务
        booster_score += min(0.25, matches * 0.08)
    booster_score = min(0.5, booster_score)
    breakdown['booster_score'] = booster_score
    breakdown['booster_matches'] = booster_matches

    # Simplicity reducers (0-0.3 reduction)
    simplicity_score = 0.0
    simplicity_matches = {}
    for category, patterns in SIMPLICITY_INDICATORS.items():
        matches = count_pattern_matches(text, patterns)
        simplicity_matches[category] = matches
        simplicity_score += min(0.1, matches * 0.03)
    simplicity_score = min(0.3, simplicity_score)
    breakdown['simplicity_reduction'] = simplicity_score
    breakdown['simplicity_matches'] = simplicity_matches

    # Code presence bonus (0-0.2)
    code_indicators = [
        r'```',  # Code blocks
        r'\b(function|class|def|const|let|var)\b',
        r'[{}()\[\]]',  # Brackets
        r'[<>]=?|[!=]=',  # Operators
    ]
    code_score = 0.0
    for pattern in code_indicators:
        if re.search(pattern, prompt):
            code_score += 0.05
    code_score = min(0.2, code_score)
    breakdown['code_presence_score'] = code_score

    # Final score
    raw_score = length_score + booster_score + code_score - simplicity_score
    final_score = max(0.0, min(1.0, raw_score))
    breakdown['raw_score'] = raw_score

    return final_score, breakdown


def get_complexity_level(score: float) -> str:
    """Convert numeric score to complexity level."""
    # 重新校准阈值以更准确地分类任务复杂度
    if score < 0.25:
        return 'simple'
    elif score < 0.50:
        return 'medium'
    else:
        return 'complex'


def analyze_complexity(prompt: str, provider: str = 'claude') -> Dict:
    """
    Full complexity analysis with model recommendation.
    """
    score, breakdown = calculate_complexity_score(prompt)
    level = get_complexity_level(score)

    # Get model recommendation
    model_rec = MODEL_RECOMMENDATIONS[level]
    recommended_model = model_rec.get(provider, model_rec['claude'])

    return {
        'complexity_score': round(score, 2),
        'complexity_level': level,
        'breakdown': breakdown,
        'recommended_model': recommended_model,
        'model_description': model_rec['description'],
        'cost_tier': {
            'simple': 'low',
            'medium': 'medium',
            'complex': 'high',
        }[level],
        'estimated_tokens': {
            'simple': '< 1,000',
            'medium': '1,000 - 5,000',
            'complex': '> 5,000',
        }[level],
    }


def main():
    try:
        from utils import validate_prompt, handle_error
        
        parser = argparse.ArgumentParser(description='LLMux Complexity Scorer')
        parser.add_argument('--prompt', '-p', type=str, help='Prompt to analyze')
        parser.add_argument('--provider', type=str, default='claude',
                           choices=['claude', 'gemini', 'ollama'],
                           help='Target provider for model recommendation')
        parser.add_argument('--json', '-j', action='store_true', help='Output as JSON')
        parser.add_argument('--verbose', '-v', action='store_true', help='Show detailed breakdown')
        args = parser.parse_args()

        # Get prompt
        if args.prompt:
            prompt = args.prompt
        elif not sys.stdin.isatty():
            input_data = sys.stdin.read().strip()
            try:
                data = json.loads(input_data)
                prompt = data.get('prompt', input_data)
            except json.JSONDecodeError:
                prompt = input_data
        else:
            parser.print_help()
            sys.exit(1)

        # 验证输入
        try:
            prompt = validate_prompt(prompt)
        except (ValueError, TypeError) as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

        # Analyze
        result = analyze_complexity(prompt, provider=args.provider)

        # Remove breakdown unless verbose
        if not args.verbose:
            del result['breakdown']

        if args.json or not sys.stdout.isatty():
            print(json.dumps(result, indent=2))
        else:
            print(f"\n{'='*50}")
            print(f"LLMux Complexity Analysis")
            print(f"{'='*50}")
            print(f"Score:        {result['complexity_score']:.2f} / 1.00")
            print(f"Level:        {result['complexity_level'].upper()}")
            print(f"Cost Tier:    {result['cost_tier']}")
            print(f"Est. Tokens:  {result['estimated_tokens']}")
            print(f"{'='*50}")
            print(f"Model:        {result['recommended_model']}")
            print(f"Description:  {result['model_description']}")
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        handle_error(e)

        if args.verbose and 'breakdown' in result:
            print(f"\n{'='*50}")
            print("Detailed Breakdown:")
            bd = result['breakdown']
            print(f"  Words: {bd['word_count']}, Chars: {bd['char_count']}")
            print(f"  Length Score: {bd['length_score']:.2f}")
            print(f"  Booster Score: {bd['booster_score']:.2f}")
            print(f"  Simplicity Reduction: -{bd['simplicity_reduction']:.2f}")
            print(f"  Code Presence: {bd['code_presence_score']:.2f}")


if __name__ == '__main__':
    main()
