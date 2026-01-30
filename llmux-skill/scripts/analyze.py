#!/usr/bin/env python3
"""
LLMux-Lite Full Analyzer - Combines all analysis modules
The main entry point for comprehensive prompt analysis.

Usage:
    echo '{"prompt": "Write code with my SSN 123-45-6789"}' | python analyze.py
    python analyze.py --prompt "Analyze this codebase"
    python analyze.py --interactive
"""

import json
import sys
import argparse
from typing import Dict, Optional

# Import sibling modules
from route import analyze_prompt as route_analyze, detect_task_type
from privacy import analyze_content as privacy_analyze, detect_pii
from complexity import analyze_complexity

# =============================================================================
# UNIFIED ANALYSIS
# =============================================================================

def full_analysis(
    prompt: str,
    force_local: bool = False,
    include_low_pii: bool = False,
    redact: bool = False,
    provider_override: Optional[str] = None,
) -> Dict:
    """
    Perform comprehensive analysis combining:
    - Task type detection
    - Privacy/PII scanning
    - Complexity scoring
    - Final routing recommendation
    """

    # 1. Privacy scan first (may override routing)
    privacy_result = privacy_analyze(prompt, include_low=include_low_pii, redact=redact)

    # 2. Task type and initial routing
    routing_result = route_analyze(prompt, force_local=force_local)

    # 3. Complexity scoring
    complexity_result = analyze_complexity(
        prompt,
        provider=provider_override or routing_result['provider']
    )

    # 4. Final decision logic
    final_provider = routing_result['provider']
    final_model = complexity_result['recommended_model']
    warnings = []
    actions = []

    # Override based on privacy
    if privacy_result['has_pii']:
        if privacy_result['recommendation'] == 'route_local_only':
            final_provider = 'ollama'
            final_model = 'qwen3:14b'
            warnings.append('CRITICAL PII detected - forcing local routing')
            actions.append('Route to Ollama (local) only')
        elif privacy_result['recommendation'] == 'route_local_preferred':
            warnings.append('High-severity PII detected - local routing recommended')
            actions.append('Consider redacting before cloud routing')
        else:
            warnings.append('PII detected - consider redacting')

    # Provider override
    if provider_override:
        final_provider = provider_override
        final_model = complexity_result['recommended_model']

    # Force local override
    if force_local:
        final_provider = 'ollama'
        final_model = 'qwen3:14b'

    # Build final result
    result = {
        'summary': {
            'provider': final_provider,
            'model': final_model,
            'task_type': routing_result['task_type'],
            'complexity': complexity_result['complexity_level'],
            'has_pii': privacy_result['has_pii'],
            'safe_to_cloud': not privacy_result['has_pii'] or
                            privacy_result['recommendation'] != 'route_local_only',
        },
        'routing': {
            'task_type': routing_result['task_type'],
            'confidence': routing_result['confidence'],
            'initial_provider': routing_result['provider'],
            'initial_model': routing_result['model'],
        },
        'privacy': {
            'pii_count': privacy_result['pii_detected'],
            'recommendation': privacy_result['recommendation'],
            'safe_providers': privacy_result['safe_providers'],
            'matches': privacy_result.get('matches', []),
        },
        'complexity': {
            'score': complexity_result['complexity_score'],
            'level': complexity_result['complexity_level'],
            'cost_tier': complexity_result['cost_tier'],
            'estimated_tokens': complexity_result['estimated_tokens'],
        },
        'final_decision': {
            'provider': final_provider,
            'model': final_model,
            'warnings': warnings,
            'actions': actions,
        },
    }

    # Add redacted content if requested
    if redact and 'redacted_content' in privacy_result:
        result['redacted_prompt'] = privacy_result['redacted_content']

    return result


def format_human_readable(result: Dict) -> str:
    """Format analysis result for human consumption."""
    lines = []
    lines.append('=' * 60)
    lines.append('         LLMux-Lite Full Analysis Report')
    lines.append('=' * 60)

    s = result['summary']
    lines.append(f"\n📍 FINAL DECISION")
    lines.append(f"   Provider:    {s['provider'].upper()}")
    lines.append(f"   Model:       {s['model']}")
    lines.append(f"   Safe Cloud:  {'✅ Yes' if s['safe_to_cloud'] else '❌ No'}")

    r = result['routing']
    lines.append(f"\n🎯 TASK ANALYSIS")
    lines.append(f"   Type:        {r['task_type'].upper()}")
    lines.append(f"   Confidence:  {r['confidence']:.0%}")

    c = result['complexity']
    lines.append(f"\n📊 COMPLEXITY")
    lines.append(f"   Score:       {c['score']:.2f} / 1.00")
    lines.append(f"   Level:       {c['level'].upper()}")
    lines.append(f"   Cost:        {c['cost_tier']}")
    lines.append(f"   Est Tokens:  {c['estimated_tokens']}")

    p = result['privacy']
    lines.append(f"\n🔒 PRIVACY")
    if p['pii_count'] == 0:
        lines.append(f"   Status:      ✅ CLEAN - No PII detected")
    else:
        lines.append(f"   Status:      ⚠️ {p['pii_count']} PII DETECTED")
        lines.append(f"   Action:      {p['recommendation'].upper()}")
        for match in p['matches'][:3]:  # Show first 3
            lines.append(f"   - [{match['severity']}] {match['type']}: {match['masked']}")

    fd = result['final_decision']
    if fd['warnings']:
        lines.append(f"\n⚠️ WARNINGS")
        for w in fd['warnings']:
            lines.append(f"   • {w}")

    if fd['actions']:
        lines.append(f"\n📋 RECOMMENDED ACTIONS")
        for a in fd['actions']:
            lines.append(f"   • {a}")

    lines.append('\n' + '=' * 60)

    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='LLMux-Lite Full Analyzer - Comprehensive prompt analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python analyze.py --prompt "Write a Python function"
  python analyze.py --prompt "My SSN is 123-45-6789" --redact
  echo '{"prompt": "..."}' | python analyze.py --json
        """
    )
    parser.add_argument('--prompt', '-p', type=str, help='Prompt to analyze')
    parser.add_argument('--local', '-l', action='store_true',
                       help='Force local routing (Ollama)')
    parser.add_argument('--provider', type=str,
                       choices=['claude', 'gemini', 'ollama'],
                       help='Override provider selection')
    parser.add_argument('--include-low-pii', action='store_true',
                       help='Include low-severity PII (IP addresses)')
    parser.add_argument('--redact', '-r', action='store_true',
                       help='Include redacted version of prompt')
    parser.add_argument('--json', '-j', action='store_true',
                       help='Output as JSON')
    parser.add_argument('--interactive', '-i', action='store_true',
                       help='Interactive mode')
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
    elif args.interactive:
        print("LLMux Full Analyzer - Interactive Mode")
        print("Enter your prompt (Ctrl+D to finish):\n")
        prompt = sys.stdin.read().strip()
    else:
        parser.print_help()
        sys.exit(1)

    # 验证输入
    try:
        from utils import validate_prompt, handle_error
        prompt = validate_prompt(prompt)
    except (ValueError, TypeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Run analysis
    try:
        result = full_analysis(
            prompt,
            force_local=args.local,
            include_low_pii=args.include_low_pii,
            redact=args.redact,
            provider_override=args.provider,
        )

        # Output
        if args.json or not sys.stdout.isatty():
            print(json.dumps(result, indent=2))
        else:
            print(format_human_readable(result))

            if args.redact and 'redacted_prompt' in result:
                print("\n📝 REDACTED PROMPT:")
                print("-" * 40)
                print(result['redacted_prompt'])
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        handle_error(e)


if __name__ == '__main__':
    main()
