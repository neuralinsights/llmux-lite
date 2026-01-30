#!/usr/bin/env python3
"""
LLMux Privacy Guard - PII Detection
Scans text for sensitive personal information (PII).

Usage:
    echo '{"content": "My SSN is 123-45-6789"}' | python privacy.py
    python privacy.py --content "My email is test@example.com"
    python privacy.py --file document.txt
"""

import json
import re
import sys
import argparse
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

# =============================================================================
# PII DETECTION PATTERNS
# =============================================================================

PII_PATTERNS: Dict[str, Dict] = {
    'SSN': {
        'pattern': r'\b\d{3}-\d{2}-\d{4}\b',
        'description': 'US Social Security Number',
        'severity': 'critical',
        'example': '123-45-6789',
    },
    'CREDIT_CARD': {
        'pattern': r'\b(?:\d{4}[- ]?){3}\d{4}\b',
        'description': 'Credit Card Number',
        'severity': 'critical',
        'example': '4111-1111-1111-1111',
    },
    'EMAIL': {
        'pattern': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'description': 'Email Address',
        'severity': 'medium',
        'example': 'user@example.com',
    },
    'PHONE': {
        'pattern': r'(?:\+1[- ]?)?(?:\(\d{3}\)\s?|\d{3}[- ]?)\d{3}[- ]?\d{4}\b',
        'description': 'US Phone Number',
        'severity': 'medium',
        'example': '+1-555-123-4567',
    },
    'PHONE_INTL': {
        'pattern': r'\b\+\d{1,3}[- ]?\d{6,14}\b',
        'description': 'International Phone Number',
        'severity': 'medium',
        'example': '+86-13812345678',
    },
    'IP_ADDRESS': {
        'pattern': r'\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b',
        'description': 'IP Address',
        'severity': 'low',
        'example': '192.168.1.1',
    },
    'API_KEY': {
        'pattern': r'\b(?:sk|pk|api|key|token|secret)[_-]?(?:live|test|prod)?[_-]?[a-zA-Z0-9]{10,}\b',
        'description': 'API Key or Token',
        'severity': 'critical',
        'example': 'sk_live_abc123...',
    },
    'AWS_KEY': {
        'pattern': r'\b(?:AKIA|ABIA|ACCA|ASIA)[A-Z0-9]{16}\b',
        'description': 'AWS Access Key',
        'severity': 'critical',
        'example': 'AKIAIOSFODNN7EXAMPLE',
    },
    'PASSPORT': {
        'pattern': r'\b[A-Z]{1,2}\d{6,9}\b',
        'description': 'Passport Number (generic)',
        'severity': 'high',
        'example': 'AB1234567',
    },
    'BANK_ACCOUNT': {
        'pattern': r'\b\d{8,17}\b',  # Generic, needs context
        'description': 'Bank Account Number (generic)',
        'severity': 'high',
        'example': '12345678901234',
        'context_required': True,  # Only flag if "account" nearby
    },
}


@dataclass
class PIIMatch:
    """Represents a detected PII match."""
    pii_type: str
    value: str
    masked: str
    position: Tuple[int, int]
    severity: str
    description: str


def mask_value(value: str, pii_type: str) -> str:
    """
    Mask a PII value for safe display.
    Shows first and last 2 characters, masks the rest.
    """
    if len(value) <= 4:
        return '*' * len(value)

    if pii_type in ['EMAIL']:
        # Special handling for email: mask local part
        at_pos = value.find('@')
        if at_pos > 2:
            return value[:2] + '*' * (at_pos - 2) + value[at_pos:]
        return value

    # Default masking: show first 2 and last 2
    return value[:2] + '*' * (len(value) - 4) + value[-2:]


def detect_pii(content: str, include_low_severity: bool = False) -> List[PIIMatch]:
    """
    Scan content for PII patterns.

    Args:
        content: Text to scan
        include_low_severity: Include low severity matches (IP addresses, etc.)

    Returns:
        List of PIIMatch objects
    """
    matches: List[PIIMatch] = []

    for pii_type, config in PII_PATTERNS.items():
        # Skip low severity unless requested
        if config['severity'] == 'low' and not include_low_severity:
            continue

        # Context-required patterns need special handling
        if config.get('context_required'):
            # Check if relevant keywords are nearby
            context_keywords = ['account', 'bank', 'routing', 'iban', 'swift']
            if not any(kw in content.lower() for kw in context_keywords):
                continue

        pattern = config['pattern']
        for match in re.finditer(pattern, content, re.IGNORECASE):
            value = match.group()
            matches.append(PIIMatch(
                pii_type=pii_type,
                value=value,
                masked=mask_value(value, pii_type),
                position=(match.start(), match.end()),
                severity=config['severity'],
                description=config['description'],
            ))

    return matches


def get_routing_recommendation(matches: List[PIIMatch]) -> Dict:
    """
    Based on detected PII, recommend routing strategy.
    """
    if not matches:
        return {
            'has_pii': False,
            'recommendation': 'route_any',
            'safe_providers': ['claude', 'gemini', 'ollama'],
            'message': 'No PII detected. Safe to route to any provider.',
        }

    # Check severity levels
    critical = [m for m in matches if m.severity == 'critical']
    high = [m for m in matches if m.severity == 'high']

    if critical:
        return {
            'has_pii': True,
            'recommendation': 'route_local_only',
            'safe_providers': ['ollama'],
            'message': f'CRITICAL: {len(critical)} critical PII detected (SSN, credit card, API key). '
                      'Route to LOCAL provider only (Ollama).',
            'action': 'block_cloud',
        }
    elif high:
        return {
            'has_pii': True,
            'recommendation': 'route_local_preferred',
            'safe_providers': ['ollama'],
            'message': f'WARNING: {len(high)} high-severity PII detected. '
                      'Strongly recommend local routing.',
            'action': 'warn_and_redact',
        }
    else:
        return {
            'has_pii': True,
            'recommendation': 'redact_and_route',
            'safe_providers': ['claude', 'gemini', 'ollama'],
            'message': f'NOTICE: {len(matches)} medium/low PII detected. '
                      'Consider redacting before cloud routing.',
            'action': 'redact_optional',
        }


def redact_content(content: str, matches: List[PIIMatch]) -> str:
    """
    Replace detected PII with masked versions.
    """
    # Sort by position (reverse) to maintain indices
    sorted_matches = sorted(matches, key=lambda m: m.position[0], reverse=True)

    redacted = content
    for match in sorted_matches:
        start, end = match.position
        redacted = redacted[:start] + f'[{match.pii_type}:{match.masked}]' + redacted[end:]

    return redacted


def analyze_content(content: str, include_low: bool = False, redact: bool = False) -> Dict:
    """
    Full privacy analysis of content.
    """
    matches = detect_pii(content, include_low_severity=include_low)
    recommendation = get_routing_recommendation(matches)

    result = {
        'pii_detected': len(matches),
        'matches': [
            {
                'type': m.pii_type,
                'masked': m.masked,
                'severity': m.severity,
                'description': m.description,
            }
            for m in matches
        ],
        **recommendation,
    }

    if redact and matches:
        result['redacted_content'] = redact_content(content, matches)

    return result


def main():
    try:
        from utils import validate_prompt, safe_read_file, handle_error
        
        parser = argparse.ArgumentParser(description='LLMux Privacy Guard - PII Detection')
        parser.add_argument('--content', '-c', type=str, help='Content to scan')
        parser.add_argument('--file', '-f', type=str, help='File to scan')
        parser.add_argument('--include-low', '-l', action='store_true',
                           help='Include low severity matches')
        parser.add_argument('--redact', '-r', action='store_true',
                           help='Output redacted content')
        parser.add_argument('--json', '-j', action='store_true', help='Output as JSON')
        args = parser.parse_args()

        # Get content from various sources
        if args.content:
            content = args.content
        elif args.file:
            # 使用安全文件读取
            try:
                content = safe_read_file(args.file)
            except (FileNotFoundError, ValueError, PermissionError, UnicodeDecodeError) as e:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)
        elif not sys.stdin.isatty():
            input_data = sys.stdin.read().strip()
            try:
                data = json.loads(input_data)
                content = data.get('content', input_data)
            except json.JSONDecodeError:
                content = input_data
        else:
            parser.print_help()
            sys.exit(1)

        # 验证输入
        try:
            content = validate_prompt(content)
        except (ValueError, TypeError) as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

        # Analyze
        result = analyze_content(content, include_low=args.include_low, redact=args.redact)

        if args.json or not sys.stdout.isatty():
            print(json.dumps(result, indent=2))
        else:
            print(f"\n{'='*50}")
            print(f"LLMux Privacy Scan Results")
            print(f"{'='*50}")

            if result['pii_detected'] == 0:
                print("Status:      CLEAN - No PII detected")
                print("Routing:     Safe for any provider")
            else:
                print(f"Status:      {result['pii_detected']} PII DETECTED")
                print(f"Severity:    {result['recommendation'].upper()}")
                print(f"Safe For:    {', '.join(result['safe_providers'])}")
                print(f"\nDetected Items:")
                for match in result['matches']:
                    print(f"  - [{match['severity'].upper()}] {match['type']}: {match['masked']}")

            print(f"\n{'='*50}")
            print(f"Recommendation: {result['message']}")

            if args.redact and 'redacted_content' in result:
                print(f"\n{'='*50}")
                print("Redacted Content:")
                print(result['redacted_content'])
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        handle_error(e)


if __name__ == '__main__':
    main()
