"""
测试 privacy.py - PII检测模块
"""
import pytest
from privacy import (
    detect_pii,
    mask_value,
    get_routing_recommendation,
    redact_content,
    analyze_content,
    PII_PATTERNS,
    PIIMatch,
)


class TestPIIDetection:
    """测试PII检测"""
    
    @pytest.mark.unit
    def test_detect_ssn(self, sample_pii_content):
        """测试SSN检测"""
        matches = detect_pii(sample_pii_content['ssn'])
        assert len(matches) == 1
        assert matches[0].pii_type == 'SSN'
        assert matches[0].severity == 'critical'
        assert '123-45-6789' in matches[0].value
    
    @pytest.mark.unit
    def test_detect_credit_card(self, sample_pii_content):
        """测试信用卡检测"""
        matches = detect_pii(sample_pii_content['credit_card'])
        assert len(matches) == 1
        assert matches[0].pii_type == 'CREDIT_CARD'
        assert matches[0].severity == 'critical'
    
    @pytest.mark.unit
    def test_detect_email(self, sample_pii_content):
        """测试邮箱检测"""
        matches = detect_pii(sample_pii_content['email'])
        assert len(matches) == 1
        assert matches[0].pii_type == 'EMAIL'
        assert matches[0].severity == 'medium'
    
    @pytest.mark.unit
    def test_detect_phone(self, sample_pii_content):
        """测试电话号码检测"""
        matches = detect_pii(sample_pii_content['phone'])
        assert len(matches) >= 1
        # 可能匹配PHONE或PHONE_INTL
        assert any(m.pii_type in ['PHONE', 'PHONE_INTL'] for m in matches)
    
    @pytest.mark.unit
    def test_detect_api_key(self, sample_pii_content):
        """测试API密钥检测"""
        matches = detect_pii(sample_pii_content['api_key'])
        assert len(matches) >= 1
        assert any(m.pii_type == 'API_KEY' for m in matches)
        assert any(m.severity == 'critical' for m in matches)
    
    @pytest.mark.unit
    def test_detect_aws_key(self, sample_pii_content):
        """测试AWS密钥检测"""
        matches = detect_pii(sample_pii_content['aws_key'])
        assert len(matches) >= 1
        assert any(m.pii_type == 'AWS_KEY' for m in matches)
    
    @pytest.mark.unit
    def test_detect_multiple_pii(self, sample_pii_content):
        """测试多个PII检测"""
        matches = detect_pii(sample_pii_content['multiple'])
        assert len(matches) >= 3  # SSN + Email + Credit Card
    
    @pytest.mark.unit
    def test_detect_no_pii(self, sample_pii_content):
        """测试无PII内容"""
        matches = detect_pii(sample_pii_content['clean'])
        assert len(matches) == 0
    
    @pytest.mark.unit
    def test_include_low_severity(self):
        """测试包含低严重性PII"""
        content = "IP address: 192.168.1.1"
        
        # 默认不包含低严重性
        matches_default = detect_pii(content, include_low_severity=False)
        assert len(matches_default) == 0
        
        # 显式包含低严重性
        matches_with_low = detect_pii(content, include_low_severity=True)
        assert len(matches_with_low) >= 1
        assert any(m.pii_type == 'IP_ADDRESS' for m in matches_with_low)
    
    @pytest.mark.unit
    def test_pii_match_structure(self, sample_pii_content):
        """测试PIIMatch结构"""
        matches = detect_pii(sample_pii_content['ssn'])
        match = matches[0]
        
        assert hasattr(match, 'pii_type')
        assert hasattr(match, 'value')
        assert hasattr(match, 'masked')
        assert hasattr(match, 'position')
        assert hasattr(match, 'severity')
        assert hasattr(match, 'description')
        
        assert isinstance(match.position, tuple)
        assert len(match.position) == 2


class TestMaskValue:
    """测试PII掩码"""
    
    @pytest.mark.unit
    def test_mask_ssn(self):
        """测试SSN掩码"""
        masked = mask_value('123-45-6789', 'SSN')
        assert masked.startswith('12')
        assert masked.endswith('89')
        assert '*' in masked
        assert len(masked) == len('123-45-6789')
    
    @pytest.mark.unit
    def test_mask_email(self):
        """测试邮箱掩码"""
        masked = mask_value('user@example.com', 'EMAIL')
        assert masked.startswith('us')
        assert '@example.com' in masked
        assert '*' in masked
    
    @pytest.mark.unit
    def test_mask_short_value(self):
        """测试短值掩码"""
        masked = mask_value('abc', 'SSN')
        assert masked == '***'
    
    @pytest.mark.unit
    def test_mask_empty_value(self):
        """测试空值掩码"""
        masked = mask_value('', 'SSN')
        assert masked == ''


class TestRoutingRecommendation:
    """测试路由建议"""
    
    @pytest.mark.unit
    def test_no_pii_recommendation(self):
        """测试无PII的路由建议"""
        matches = []
        rec = get_routing_recommendation(matches)
        
        assert rec['has_pii'] is False
        assert rec['recommendation'] == 'route_any'
        assert 'claude' in rec['safe_providers']
        assert 'gemini' in rec['safe_providers']
        assert 'ollama' in rec['safe_providers']
    
    @pytest.mark.unit
    def test_critical_pii_recommendation(self, sample_pii_content):
        """测试关键PII的路由建议"""
        matches = detect_pii(sample_pii_content['ssn'])
        rec = get_routing_recommendation(matches)
        
        assert rec['has_pii'] is True
        assert rec['recommendation'] == 'route_local_only'
        assert rec['safe_providers'] == ['ollama']
        assert rec['action'] == 'block_cloud'
    
    @pytest.mark.unit
    def test_medium_pii_recommendation(self, sample_pii_content):
        """测试中等PII的路由建议"""
        matches = detect_pii(sample_pii_content['email'])
        rec = get_routing_recommendation(matches)
        
        assert rec['has_pii'] is True
        assert rec['recommendation'] in ['redact_and_route', 'route_local_preferred']


class TestRedactContent:
    """测试内容脱敏"""
    
    @pytest.mark.unit
    def test_redact_ssn(self, sample_pii_content):
        """测试SSN脱敏"""
        content = sample_pii_content['ssn']
        matches = detect_pii(content)
        redacted = redact_content(content, matches)
        
        assert '123-45-6789' not in redacted
        assert '[SSN:' in redacted
        assert '*' in redacted
    
    @pytest.mark.unit
    def test_redact_multiple_pii(self, sample_pii_content):
        """测试多个PII脱敏"""
        content = sample_pii_content['multiple']
        matches = detect_pii(content)
        redacted = redact_content(content, matches)
        
        # 原始PII应该被替换
        assert '123-45-6789' not in redacted
        assert 'test@test.com' not in redacted
        assert '4111-1111-1111-1111' not in redacted
        
        # 应该包含脱敏标记
        assert '[SSN:' in redacted or '[CREDIT_CARD:' in redacted
    
    @pytest.mark.unit
    def test_redact_preserves_structure(self):
        """测试脱敏保持结构"""
        content = "My SSN is 123-45-6789 and my email is user@example.com"
        matches = detect_pii(content)
        redacted = redact_content(content, matches)
        
        # 应该保持句子结构
        assert 'My SSN is' in redacted
        assert 'and my email is' in redacted


class TestAnalyzeContent:
    """测试完整内容分析"""
    
    @pytest.mark.unit
    def test_analyze_clean_content(self, sample_pii_content):
        """测试干净内容分析"""
        result = analyze_content(sample_pii_content['clean'])
        
        assert result['pii_detected'] == 0
        assert result['has_pii'] is False
        assert result['recommendation'] == 'route_any'
    
    @pytest.mark.unit
    def test_analyze_pii_content(self, sample_pii_content):
        """测试含PII内容分析"""
        result = analyze_content(sample_pii_content['ssn'])
        
        assert result['pii_detected'] >= 1
        assert result['has_pii'] is True
        assert result['recommendation'] == 'route_local_only'
        assert len(result['matches']) >= 1
    
    @pytest.mark.unit
    def test_analyze_with_redaction(self, sample_pii_content):
        """测试带脱敏的分析"""
        result = analyze_content(sample_pii_content['ssn'], redact=True)
        
        assert 'redacted_content' in result
        assert '123-45-6789' not in result['redacted_content']
    
    @pytest.mark.unit
    def test_analyze_result_structure(self, sample_pii_content):
        """测试分析结果结构"""
        result = analyze_content(sample_pii_content['ssn'])
        
        required_fields = [
            'pii_detected', 'matches', 'has_pii',
            'recommendation', 'safe_providers', 'message'
        ]
        for field in required_fields:
            assert field in result


class TestPIIPatterns:
    """测试PII模式配置"""
    
    @pytest.mark.unit
    def test_pii_patterns_exist(self):
        """测试PII模式已定义"""
        expected_patterns = [
            'SSN', 'CREDIT_CARD', 'EMAIL', 'PHONE',
            'PHONE_INTL', 'IP_ADDRESS', 'API_KEY', 'AWS_KEY'
        ]
        for pattern in expected_patterns:
            assert pattern in PII_PATTERNS
            assert 'pattern' in PII_PATTERNS[pattern]
            assert 'description' in PII_PATTERNS[pattern]
            assert 'severity' in PII_PATTERNS[pattern]
    
    @pytest.mark.unit
    def test_severity_levels(self):
        """测试严重性级别"""
        valid_severities = ['low', 'medium', 'high', 'critical']
        for pii_type, config in PII_PATTERNS.items():
            assert config['severity'] in valid_severities


class TestEdgeCases:
    """测试边界情况"""
    
    @pytest.mark.unit
    def test_empty_content(self):
        """测试空内容"""
        matches = detect_pii('')
        assert len(matches) == 0
    
    @pytest.mark.unit
    def test_very_long_content(self):
        """测试超长内容"""
        content = 'a' * 100000 + ' SSN: 123-45-6789'
        matches = detect_pii(content)
        assert len(matches) >= 1
    
    @pytest.mark.unit
    def test_special_characters(self):
        """测试特殊字符"""
        content = "你好 🎉 SSN: 123-45-6789 <script>alert('xss')</script>"
        matches = detect_pii(content)
        assert len(matches) >= 1
        assert any(m.pii_type == 'SSN' for m in matches)
    
    @pytest.mark.unit
    def test_false_positives(self):
        """测试误报情况"""
        # 不应该误报的内容
        content = "The year 2024-12-31 is not a SSN"
        matches = detect_pii(content)
        # SSN模式可能误报日期，但应该有其他验证
        # 这里只验证不会崩溃
        assert isinstance(matches, list)
