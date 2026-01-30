"""
测试 route.py - 智能路由模块
"""
import pytest
from route import (
    detect_task_type,
    select_provider,
    select_model,
    analyze_prompt,
    TASK_PATTERNS,
    PROVIDER_STRENGTHS,
)


class TestTaskTypeDetection:
    """测试任务类型检测"""
    
    @pytest.mark.unit
    def test_detect_code_task(self):
        """测试代码任务检测"""
        task_type, confidence = detect_task_type("Write a Python function to parse JSON")
        assert task_type == 'code'
        assert confidence > 0.0
    
    @pytest.mark.unit
    def test_detect_creative_task(self):
        """测试创意任务检测"""
        task_type, confidence = detect_task_type("Write a poem about the ocean")
        assert task_type == 'creative'
        assert confidence > 0.0
    
    @pytest.mark.unit
    def test_detect_math_task(self):
        """测试数学任务检测"""
        task_type, confidence = detect_task_type("Calculate the integral of x^2")
        assert task_type == 'math'
        assert confidence > 0.0
    
    @pytest.mark.unit
    def test_detect_analysis_task(self):
        """测试分析任务检测"""
        task_type, confidence = detect_task_type("Analyze and compare these two approaches")
        assert task_type == 'analysis'
        assert confidence > 0.0
    
    @pytest.mark.unit
    def test_detect_translation_task(self):
        """测试翻译任务检测"""
        task_type, confidence = detect_task_type("Translate this to Spanish")
        assert task_type == 'translation'
        assert confidence > 0.0
    
    @pytest.mark.unit
    def test_detect_general_task(self):
        """测试通用任务检测"""
        task_type, confidence = detect_task_type("Hello world")
        assert task_type == 'general'
        assert confidence == 0.5
    
    @pytest.mark.unit
    def test_empty_prompt(self):
        """测试空prompt"""
        task_type, confidence = detect_task_type("")
        assert task_type == 'general'
        assert confidence == 0.5
    
    @pytest.mark.unit
    def test_confidence_normalization(self):
        """测试置信度归一化"""
        # 多个关键词应该增加置信度
        task_type, confidence = detect_task_type(
            "Write Python code function class method debug refactor"
        )
        assert task_type == 'code'
        assert 0.0 <= confidence <= 1.0
    
    @pytest.mark.unit
    def test_case_insensitive(self):
        """测试大小写不敏感"""
        task1, conf1 = detect_task_type("WRITE PYTHON CODE")
        task2, conf2 = detect_task_type("write python code")
        assert task1 == task2 == 'code'
        assert conf1 == conf2


class TestProviderSelection:
    """测试提供商选择"""
    
    @pytest.mark.unit
    def test_select_provider_for_code(self):
        """测试代码任务选择Claude"""
        provider = select_provider('code')
        assert provider == 'claude'
    
    @pytest.mark.unit
    def test_select_provider_for_creative(self):
        """测试创意任务选择Gemini"""
        provider = select_provider('creative')
        assert provider == 'gemini'
    
    @pytest.mark.unit
    def test_select_provider_for_math(self):
        """测试数学任务选择Claude"""
        provider = select_provider('math')
        assert provider == 'claude'
    
    @pytest.mark.unit
    def test_select_provider_for_translation(self):
        """测试翻译任务选择Gemini"""
        provider = select_provider('translation')
        assert provider == 'gemini'
    
    @pytest.mark.unit
    def test_force_local_override(self):
        """测试强制本地路由"""
        provider = select_provider('code', force_local=True)
        assert provider == 'ollama'
    
    @pytest.mark.unit
    def test_unknown_task_fallback(self):
        """测试未知任务类型回退到Claude"""
        provider = select_provider('unknown_task_type')
        assert provider == 'claude'


class TestModelSelection:
    """测试模型选择"""
    
    @pytest.mark.unit
    def test_select_fast_model_claude(self):
        """测试选择Claude快速模型"""
        model = select_model('claude', 'fast')
        assert model == 'claude-haiku-4'
    
    @pytest.mark.unit
    def test_select_balanced_model_claude(self):
        """测试选择Claude平衡模型"""
        model = select_model('claude', 'balanced')
        assert model == 'claude-sonnet-4'
    
    @pytest.mark.unit
    def test_select_powerful_model_claude(self):
        """测试选择Claude强力模型"""
        model = select_model('claude', 'powerful')
        assert model == 'claude-opus-4-5'
    
    @pytest.mark.unit
    def test_select_model_gemini(self):
        """测试选择Gemini模型"""
        model = select_model('gemini', 'balanced')
        assert model == 'gemini-3-flash'
    
    @pytest.mark.unit
    def test_select_model_ollama(self):
        """测试选择Ollama模型"""
        model = select_model('ollama', 'powerful')
        assert model == 'qwen3:14b'
    
    @pytest.mark.unit
    def test_unknown_provider_fallback(self):
        """测试未知提供商回退"""
        model = select_model('unknown_provider', 'balanced')
        assert model == 'claude-sonnet-4'


class TestAnalyzePrompt:
    """测试完整的prompt分析"""
    
    @pytest.mark.unit
    def test_analyze_simple_code_prompt(self, sample_prompts):
        """测试简单代码prompt分析"""
        result = analyze_prompt(sample_prompts['code_simple'])
        
        assert result['task_type'] == 'code'
        assert result['provider'] == 'claude'
        assert result['complexity'] == 'fast'
        assert 'model' in result
        assert 'reasoning' in result
    
    @pytest.mark.unit
    def test_analyze_complex_code_prompt(self, sample_prompts):
        """测试复杂代码prompt分析"""
        result = analyze_prompt(sample_prompts['code_complex'])
        
        assert result['task_type'] in ['code', 'analysis']
        assert result['provider'] == 'claude'
        assert result['complexity'] in ['balanced', 'powerful']
    
    @pytest.mark.unit
    def test_analyze_with_force_local(self, sample_prompts):
        """测试强制本地路由"""
        result = analyze_prompt(sample_prompts['code_simple'], force_local=True)
        
        assert result['provider'] == 'ollama'
    
    @pytest.mark.unit
    def test_complexity_based_on_length(self):
        """测试基于长度的复杂度评估"""
        # 短prompt -> fast
        short_result = analyze_prompt("Fix typo")
        assert short_result['complexity'] == 'fast'
        assert short_result['word_count'] < 20
        
        # 中等prompt -> balanced
        medium_result = analyze_prompt("Write a Python function to parse JSON and handle errors gracefully")
        assert medium_result['complexity'] in ['fast', 'balanced']
        assert 20 <= medium_result['word_count'] < 100
        
        # 长prompt -> powerful
        long_prompt = "Analyze this entire codebase " + "with detailed analysis " * 20
        long_result = analyze_prompt(long_prompt)
        assert long_result['complexity'] == 'powerful'
        assert long_result['word_count'] >= 100
    
    @pytest.mark.unit
    def test_result_structure(self, sample_prompts):
        """测试返回结果结构"""
        result = analyze_prompt(sample_prompts['code_simple'])
        
        # 验证所有必需字段存在
        required_fields = [
            'task_type', 'confidence', 'provider', 
            'model', 'complexity', 'word_count', 'reasoning'
        ]
        for field in required_fields:
            assert field in result
        
        # 验证类型
        assert isinstance(result['task_type'], str)
        assert isinstance(result['confidence'], (int, float))
        assert isinstance(result['provider'], str)
        assert isinstance(result['model'], str)
        assert isinstance(result['complexity'], str)
        assert isinstance(result['word_count'], int)
        assert isinstance(result['reasoning'], str)
    
    @pytest.mark.unit
    def test_confidence_range(self, sample_prompts):
        """测试置信度范围"""
        for prompt in sample_prompts.values():
            if prompt:  # 跳过空字符串
                result = analyze_prompt(prompt)
                assert 0.0 <= result['confidence'] <= 1.0


class TestTaskPatterns:
    """测试任务模式配置"""
    
    @pytest.mark.unit
    def test_task_patterns_exist(self):
        """测试任务模式已定义"""
        expected_tasks = ['code', 'creative', 'math', 'analysis', 'translation']
        for task in expected_tasks:
            assert task in TASK_PATTERNS
            assert isinstance(TASK_PATTERNS[task], list)
            assert len(TASK_PATTERNS[task]) > 0
    
    @pytest.mark.unit
    def test_provider_strengths_exist(self):
        """测试提供商配置已定义"""
        expected_providers = ['claude', 'gemini', 'ollama']
        for provider in expected_providers:
            assert provider in PROVIDER_STRENGTHS
            assert 'strengths' in PROVIDER_STRENGTHS[provider]
            assert 'weight' in PROVIDER_STRENGTHS[provider]
            assert 'models' in PROVIDER_STRENGTHS[provider]
