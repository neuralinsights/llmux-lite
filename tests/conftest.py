"""
pytest配置和共享fixtures
"""
import pytest
import sys
from pathlib import Path

# 添加llmux-skill到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'llmux-skill' / 'scripts'))


# ============================================================================
# 共享Fixtures
# ============================================================================

@pytest.fixture
def sample_prompts():
    """测试用的示例prompts"""
    return {
        'code_simple': 'Write a Python function',
        'code_complex': 'Analyze this 500-line codebase and suggest architectural improvements with detailed refactoring plan',
        'creative': 'Write a poem about the ocean',
        'math': 'Calculate the integral of x^2',
        'analysis': 'Compare and contrast Python and JavaScript',
        'translation': 'Translate this to Spanish',
        'empty': '',
        'very_long': 'a' * 10000,
        'special_chars': '你好 🎉 <script>alert("xss")</script>',
    }


@pytest.fixture
def sample_pii_content():
    """测试用的PII内容"""
    return {
        'ssn': 'My SSN is 123-45-6789',
        'credit_card': 'Card number: 4111-2222-3333-4444',
        'email': 'Contact me at user@example.com',
        'phone': 'Call me at +1-555-123-4567',
        'api_key': 'API key: sk_live_abc123def456ghi789',
        'aws_key': 'AWS key: AKIAIOSFODNN7EXAMPLE',
        'multiple': 'SSN: 123-45-6789, Email: test@test.com, Card: 4111-1111-1111-1111',
        'clean': 'This is a clean text with no PII',
    }


@pytest.fixture
def mock_logger(mocker):
    """Mock logger to avoid log output during tests"""
    return mocker.patch('logging.Logger')
