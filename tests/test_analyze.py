"""
测试 analyze.py - 综合分析模块
"""
import pytest
from analyze import (
    full_analysis,
    format_human_readable,
)


class TestFullAnalysis:
    """测试完整分析"""
    
    @pytest.mark.unit
    def test_analyze_clean_prompt(self, sample_prompts):
        """测试干净prompt分析"""
        result = full_analysis(sample_prompts['code_simple'])
        
        assert 'summary' in result
        assert 'routing' in result
        assert 'privacy' in result
        assert 'complexity' in result
        assert 'final_decision' in result
    
    @pytest.mark.unit
    def test_analyze_with_pii(self, sample_pii_content):
        """测试含PII的分析"""
        prompt = f"Write code with {sample_pii_content['ssn']}"
        result = full_analysis(prompt)
        
        # PII应该触发本地路由
        assert result['summary']['provider'] == 'ollama'
        assert result['summary']['has_pii'] is True
        assert result['summary']['safe_to_cloud'] is False
        assert len(result['final_decision']['warnings']) > 0
    
    @pytest.mark.unit
    def test_pii_overrides_task_type(self, sample_pii_content):
        """测试PII优先级高于任务类型"""
        # 代码任务通常路由到Claude，但有PII应该路由到Ollama
        prompt = f"Write Python function with SSN {sample_pii_content['ssn']}"
        result = full_analysis(prompt)
        
        assert result['routing']['task_type'] == 'code'
        assert result['routing']['initial_provider'] == 'claude'
        # 但最终决策应该是Ollama
        assert result['final_decision']['provider'] == 'ollama'
    
    @pytest.mark.unit
    def test_force_local_override(self, sample_prompts):
        """测试强制本地路由"""
        result = full_analysis(sample_prompts['code_simple'], force_local=True)
        
        assert result['final_decision']['provider'] == 'ollama'
    
    @pytest.mark.unit
    def test_provider_override(self, sample_prompts):
        """测试提供商覆盖"""
        result = full_analysis(sample_prompts['code_simple'], provider_override='gemini')
        
        assert result['final_decision']['provider'] == 'gemini'
    
    @pytest.mark.unit
    def test_redaction(self, sample_pii_content):
        """测试内容脱敏"""
        prompt = f"Help with {sample_pii_content['ssn']}"
        result = full_analysis(prompt, redact=True)
        
        assert 'redacted_prompt' in result
        assert '123-45-6789' not in result['redacted_prompt']
    
    @pytest.mark.unit
    def test_summary_structure(self, sample_prompts):
        """测试summary结构"""
        result = full_analysis(sample_prompts['code_simple'])
        summary = result['summary']
        
        required_fields = [
            'provider', 'model', 'task_type',
            'complexity', 'has_pii', 'safe_to_cloud'
        ]
        for field in required_fields:
            assert field in summary
    
    @pytest.mark.unit
    def test_routing_structure(self, sample_prompts):
        """测试routing结构"""
        result = full_analysis(sample_prompts['code_simple'])
        routing = result['routing']
        
        required_fields = [
            'task_type', 'confidence', 'initial_provider', 'initial_model'
        ]
        for field in required_fields:
            assert field in routing
    
    @pytest.mark.unit
    def test_privacy_structure(self, sample_prompts):
        """测试privacy结构"""
        result = full_analysis(sample_prompts['code_simple'])
        privacy = result['privacy']
        
        required_fields = [
            'pii_count', 'recommendation', 'safe_providers', 'matches'
        ]
        for field in required_fields:
            assert field in privacy
    
    @pytest.mark.unit
    def test_complexity_structure(self, sample_prompts):
        """测试complexity结构"""
        result = full_analysis(sample_prompts['code_simple'])
        complexity = result['complexity']
        
        required_fields = [
            'score', 'level', 'cost_tier', 'estimated_tokens'
        ]
        for field in required_fields:
            assert field in complexity
    
    @pytest.mark.unit
    def test_final_decision_structure(self, sample_prompts):
        """测试final_decision结构"""
        result = full_analysis(sample_prompts['code_simple'])
        final = result['final_decision']
        
        required_fields = ['provider', 'model', 'warnings', 'actions']
        for field in required_fields:
            assert field in final


class TestWarningsAndActions:
    """测试警告和行动建议"""
    
    @pytest.mark.unit
    def test_critical_pii_warning(self, sample_pii_content):
        """测试关键PII警告"""
        prompt = f"Code with {sample_pii_content['ssn']}"
        result = full_analysis(prompt)
        
        warnings = result['final_decision']['warnings']
        assert len(warnings) > 0
        assert any('CRITICAL PII' in w for w in warnings)
    
    @pytest.mark.unit
    def test_high_pii_warning(self, sample_pii_content):
        """测试高级PII警告"""
        # Email是medium级别，但多个可能触发警告
        prompt = f"Email: {sample_pii_content['email']}"
        result = full_analysis(prompt)
        
        # 应该有PII检测
        assert result['summary']['has_pii'] is True
    
    @pytest.mark.unit
    def test_no_warnings_clean_prompt(self, sample_prompts):
        """测试干净prompt无警告"""
        result = full_analysis(sample_prompts['code_simple'])
        
        warnings = result['final_decision']['warnings']
        # 干净prompt应该没有警告
        assert len(warnings) == 0


class TestFormatHumanReadable:
    """测试人类可读格式化"""
    
    @pytest.mark.unit
    def test_format_clean_result(self, sample_prompts):
        """测试格式化干净结果"""
        result = full_analysis(sample_prompts['code_simple'])
        formatted = format_human_readable(result)
        
        assert isinstance(formatted, str)
        assert 'FINAL DECISION' in formatted
        assert 'TASK ANALYSIS' in formatted
        assert 'COMPLEXITY' in formatted
        assert 'PRIVACY' in formatted
    
    @pytest.mark.unit
    def test_format_with_pii(self, sample_pii_content):
        """测试格式化含PII结果"""
        prompt = f"Code with {sample_pii_content['ssn']}"
        result = full_analysis(prompt)
        formatted = format_human_readable(result)
        
        assert 'WARNINGS' in formatted
        assert 'RECOMMENDED ACTIONS' in formatted
    
    @pytest.mark.unit
    def test_format_includes_key_info(self, sample_prompts):
        """测试格式化包含关键信息"""
        result = full_analysis(sample_prompts['code_complex'])
        formatted = format_human_readable(result)
        
        # 应该包含提供商和模型
        assert result['summary']['provider'].upper() in formatted
        assert result['summary']['model'] in formatted


class TestIntegration:
    """测试模块集成"""
    
    @pytest.mark.integration
    def test_all_modules_integrated(self, sample_prompts):
        """测试所有模块集成"""
        result = full_analysis(sample_prompts['code_complex'])
        
        # 应该调用了route模块
        assert result['routing']['task_type'] is not None
        
        # 应该调用了privacy模块
        assert 'pii_count' in result['privacy']
        
        # 应该调用了complexity模块
        assert 'score' in result['complexity']
    
    @pytest.mark.integration
    def test_decision_logic_flow(self, sample_pii_content):
        """测试决策逻辑流程"""
        # 1. 代码任务 -> Claude
        # 2. 检测到PII -> 覆盖为Ollama
        # 3. 最终决策应该是Ollama
        
        prompt = f"Write Python code with SSN: {sample_pii_content['ssn']}"
        result = full_analysis(prompt)
        
        # 验证决策流程
        assert result['routing']['initial_provider'] == 'claude'
        assert result['privacy']['pii_count'] > 0
        assert result['final_decision']['provider'] == 'ollama'


class TestEdgeCases:
    """测试边界情况"""
    
    @pytest.mark.unit
    def test_empty_prompt(self):
        """测试空prompt"""
        result = full_analysis("")
        # 应该不崩溃，返回合理默认值
        assert 'summary' in result
    
    @pytest.mark.unit
    def test_very_long_prompt(self):
        """测试超长prompt"""
        long_prompt = "analyze code " * 1000
        result = full_analysis(long_prompt)
        # 应该正确处理
        assert result['complexity']['level'] in ['medium', 'complex']
    
    @pytest.mark.unit
    def test_special_characters(self):
        """测试特殊字符"""
        prompt = "你好 🎉 Write code <script>alert('xss')</script>"
        result = full_analysis(prompt)
        # 应该不崩溃
        assert 'summary' in result
