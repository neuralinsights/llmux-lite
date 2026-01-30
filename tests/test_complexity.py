"""
测试 complexity.py - 复杂度评分模块
"""
import pytest
from complexity import (
    calculate_complexity_score,
    get_complexity_level,
    analyze_complexity,
    count_pattern_matches,
    COMPLEXITY_BOOSTERS,
    SIMPLICITY_INDICATORS,
    MODEL_RECOMMENDATIONS,
)


class TestComplexityScoring:
    """测试复杂度评分"""
    
    @pytest.mark.unit
    def test_simple_task_score(self):
        """测试简单任务评分"""
        score, breakdown = calculate_complexity_score("Fix typo")
        assert score < 0.25
        assert 'word_count' in breakdown
        assert breakdown['word_count'] == 2
    
    @pytest.mark.unit
    def test_medium_task_score(self):
        """测试中等任务评分"""
        prompt = "Write a Python function to parse JSON and handle errors"
        score, breakdown = calculate_complexity_score(prompt)
        # 应该在简单和复杂之间
        assert 0.15 <= score <= 0.60
    
    @pytest.mark.unit
    def test_complex_task_score(self):
        """测试复杂任务评分"""
        prompt = "Analyze this 500-line codebase and suggest architectural improvements with detailed refactoring plan and performance optimization strategies"
        score, breakdown = calculate_complexity_score(prompt)
        # 复杂任务应该有较高分数
        assert score >= 0.25
    
    @pytest.mark.unit
    def test_score_normalization(self):
        """测试分数归一化"""
        # 超长prompt也应该在0-1范围内
        long_prompt = "analyze refactor optimize " * 100
        score, _ = calculate_complexity_score(long_prompt)
        assert 0.0 <= score <= 1.0
    
    @pytest.mark.unit
    def test_breakdown_structure(self):
        """测试breakdown结构"""
        _, breakdown = calculate_complexity_score("Test prompt")
        
        required_fields = [
            'word_count', 'char_count', 'sentence_count',
            'length_score', 'booster_score', 'simplicity_reduction',
            'code_presence_score', 'raw_score'
        ]
        for field in required_fields:
            assert field in breakdown


class TestComplexityLevel:
    """测试复杂度级别分类"""
    
    @pytest.mark.unit
    def test_simple_level(self):
        """测试简单级别"""
        assert get_complexity_level(0.10) == 'simple'
        assert get_complexity_level(0.24) == 'simple'
    
    @pytest.mark.unit
    def test_medium_level(self):
        """测试中等级别"""
        assert get_complexity_level(0.25) == 'medium'
        assert get_complexity_level(0.40) == 'medium'
        assert get_complexity_level(0.49) == 'medium'
    
    @pytest.mark.unit
    def test_complex_level(self):
        """测试复杂级别"""
        assert get_complexity_level(0.50) == 'complex'
        assert get_complexity_level(0.80) == 'complex'
        assert get_complexity_level(1.00) == 'complex'
    
    @pytest.mark.unit
    def test_boundary_values(self):
        """测试边界值"""
        assert get_complexity_level(0.0) == 'simple'
        assert get_complexity_level(0.25) == 'medium'
        assert get_complexity_level(0.50) == 'complex'


class TestAnalyzeComplexity:
    """测试完整复杂度分析"""
    
    @pytest.mark.unit
    def test_analyze_simple_prompt(self):
        """测试简单prompt分析"""
        result = analyze_complexity("Fix typo")
        
        assert result['complexity_level'] == 'simple'
        assert result['cost_tier'] == 'low'
        assert result['estimated_tokens'] == '< 1,000'
    
    @pytest.mark.unit
    def test_analyze_complex_prompt(self):
        """测试复杂prompt分析"""
        prompt = "Analyze this entire codebase and suggest architectural improvements with detailed refactoring plan"
        result = analyze_complexity(prompt)
        
        # 应该被评为中等或复杂
        assert result['complexity_level'] in ['medium', 'complex']
    
    @pytest.mark.unit
    def test_model_recommendation_claude(self):
        """测试Claude模型推荐"""
        result = analyze_complexity("Simple task", provider='claude')
        assert result['recommended_model'] == 'claude-haiku-4'
        
        result = analyze_complexity("Medium complexity task with some details", provider='claude')
        assert result['recommended_model'] == 'claude-sonnet-4'
    
    @pytest.mark.unit
    def test_model_recommendation_gemini(self):
        """测试Gemini模型推荐"""
        result = analyze_complexity("Simple task", provider='gemini')
        assert result['recommended_model'] == 'gemini-3-flash'
    
    @pytest.mark.unit
    def test_model_recommendation_ollama(self):
        """测试Ollama模型推荐"""
        result = analyze_complexity("Simple task", provider='ollama')
        assert result['recommended_model'] in ['qwen2.5:0.5b', 'qwen3:14b']
    
    @pytest.mark.unit
    def test_result_structure(self):
        """测试结果结构"""
        result = analyze_complexity("Test prompt")
        
        required_fields = [
            'complexity_score', 'complexity_level', 'breakdown',
            'recommended_model', 'model_description', 'cost_tier', 'estimated_tokens'
        ]
        for field in required_fields:
            assert field in result


class TestPatternMatching:
    """测试模式匹配"""
    
    @pytest.mark.unit
    def test_count_pattern_matches(self):
        """测试模式计数"""
        patterns = [r'\bcode\b', r'\bfunction\b', r'\bpython\b']
        text = "Write Python code with function"
        count = count_pattern_matches(text, patterns)
        assert count == 3
    
    @pytest.mark.unit
    def test_case_insensitive_matching(self):
        """测试大小写不敏感匹配"""
        patterns = [r'\bcode\b']
        assert count_pattern_matches("CODE", patterns) == 1
        assert count_pattern_matches("code", patterns) == 1
        assert count_pattern_matches("Code", patterns) == 1
    
    @pytest.mark.unit
    def test_no_matches(self):
        """测试无匹配"""
        patterns = [r'\bxyzabc\b']
        count = count_pattern_matches("normal text", patterns)
        assert count == 0


class TestComplexityBoosters:
    """测试复杂度增强因子"""
    
    @pytest.mark.unit
    def test_multi_step_booster(self):
        """测试多步骤增强"""
        prompt = "First do this, then do that, and finally complete"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['booster_matches']['multi_step'] > 0
    
    @pytest.mark.unit
    def test_reasoning_booster(self):
        """测试推理增强"""
        prompt = "Analyze and evaluate the trade-offs between these approaches"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['booster_matches']['reasoning'] > 0
    
    @pytest.mark.unit
    def test_code_complex_booster(self):
        """测试代码复杂度增强"""
        prompt = "Refactor and optimize the entire codebase for performance"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['booster_matches']['code_complex'] > 0


class TestSimplicityIndicators:
    """测试简单性指标"""
    
    @pytest.mark.unit
    def test_quick_fix_indicator(self):
        """测试快速修复指标"""
        prompt = "Fix this typo"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['simplicity_matches']['quick_fix'] > 0
    
    @pytest.mark.unit
    def test_simple_query_indicator(self):
        """测试简单查询指标"""
        prompt = "What is a function?"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['simplicity_matches']['simple_query'] > 0


class TestCodePresenceDetection:
    """测试代码存在检测"""
    
    @pytest.mark.unit
    def test_code_block_detection(self):
        """测试代码块检测"""
        prompt = "Here is code: ```python\ndef foo(): pass\n```"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['code_presence_score'] > 0
    
    @pytest.mark.unit
    def test_code_keywords_detection(self):
        """测试代码关键词检测"""
        prompt = "function foo() { const x = 10; }"
        score, breakdown = calculate_complexity_score(prompt)
        assert breakdown['code_presence_score'] > 0


class TestEdgeCases:
    """测试边界情况"""
    
    @pytest.mark.unit
    def test_empty_prompt(self):
        """测试空prompt"""
        score, breakdown = calculate_complexity_score("")
        assert score == 0.0
        assert breakdown['word_count'] == 0
    
    @pytest.mark.unit
    def test_very_long_prompt(self):
        """测试超长prompt"""
        long_prompt = "word " * 10000
        score, breakdown = calculate_complexity_score(long_prompt)
        assert 0.0 <= score <= 1.0
        assert breakdown['word_count'] == 10000
    
    @pytest.mark.unit
    def test_special_characters(self):
        """测试特殊字符"""
        prompt = "你好 🎉 <script>alert('xss')</script>"
        score, breakdown = calculate_complexity_score(prompt)
        assert 0.0 <= score <= 1.0


class TestModelRecommendations:
    """测试模型推荐配置"""
    
    @pytest.mark.unit
    def test_model_recommendations_exist(self):
        """测试模型推荐已定义"""
        expected_levels = ['simple', 'medium', 'complex']
        for level in expected_levels:
            assert level in MODEL_RECOMMENDATIONS
            assert 'claude' in MODEL_RECOMMENDATIONS[level]
            assert 'gemini' in MODEL_RECOMMENDATIONS[level]
            assert 'ollama' in MODEL_RECOMMENDATIONS[level]
            assert 'description' in MODEL_RECOMMENDATIONS[level]
