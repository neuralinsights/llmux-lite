"""
测试 handoff.py - 多模型切换模块
"""
import pytest
import json
from datetime import datetime
from handoff import (
    ProgressiveSummarizer,
    HandoffMessage,
    SessionManager,
)


class TestProgressiveSummarizer:
    """测试渐进式摘要器"""
    
    @pytest.mark.unit
    def test_initialization(self):
        """测试初始化"""
        summarizer = ProgressiveSummarizer()
        assert summarizer.rolling_summary == ""
        assert len(summarizer.recent_turns) == 0
        assert len(summarizer.key_decisions) == 0
    
    @pytest.mark.unit
    def test_add_turn(self):
        """测试添加对话轮次"""
        summarizer = ProgressiveSummarizer()
        summarizer.add_turn("user", "Write Python code")
        
        assert len(summarizer.recent_turns) == 1
        assert summarizer.recent_turns[0]['role'] == 'user'
        assert summarizer.recent_turns[0]['content'] == 'Write Python code'
    
    @pytest.mark.unit
    def test_extract_decisions(self):
        """测试提取决策"""
        summarizer = ProgressiveSummarizer()
        summarizer.add_turn("assistant", "I decided to use Python for this task")
        
        assert len(summarizer.key_decisions) > 0
    
    @pytest.mark.unit
    def test_extract_code_artifacts(self):
        """测试提取代码工件"""
        summarizer = ProgressiveSummarizer()
        summarizer.add_turn("assistant", "Here's the code:\n```python\ndef foo(): pass\n```")
        
        assert len(summarizer.key_artifacts) > 0
        assert 'CODE' in summarizer.key_artifacts[0]
    
    @pytest.mark.unit
    def test_extract_errors(self):
        """测试提取错误"""
        summarizer = ProgressiveSummarizer()
        summarizer.add_turn("assistant", "Error: Failed to process the request")
        
        assert len(summarizer.errors_encountered) > 0
    
    @pytest.mark.unit
    def test_compression_trigger(self):
        """测试压缩触发"""
        summarizer = ProgressiveSummarizer(max_recent_turns=2)
        
        # 添加多个轮次
        for i in range(5):
            summarizer.add_turn("user", f"Message {i}")
        
        # 应该只保留最近2个
        assert len(summarizer.recent_turns) <= 2
        # 应该有滚动摘要
        assert summarizer.rolling_summary != ""
    
    @pytest.mark.unit
    def test_get_compressed_context(self):
        """测试获取压缩上下文"""
        summarizer = ProgressiveSummarizer()
        summarizer.add_turn("user", "Write code")
        summarizer.add_turn("assistant", "Here's the code")
        
        context = summarizer.get_compressed_context()
        assert isinstance(context, str)
        assert len(context) > 0
    
    @pytest.mark.unit
    def test_get_stats(self):
        """测试获取统计信息"""
        summarizer = ProgressiveSummarizer()
        summarizer.add_turn("user", "Test message")
        
        stats = summarizer.get_stats()
        assert 'total_turns' in stats
        assert 'summary_tokens' in stats
        assert 'recent_tokens' in stats
        assert stats['total_turns'] == 1


class TestHandoffMessage:
    """测试切换消息"""
    
    @pytest.mark.unit
    def test_initialization(self):
        """测试初始化"""
        msg = HandoffMessage(
            source_model="claude",
            target_model="gemini",
            task_summary="Write code"
        )
        
        assert msg.source_model == "claude"
        assert msg.target_model == "gemini"
        assert msg.task_summary == "Write code"
    
    @pytest.mark.unit
    def test_to_dict(self):
        """测试转换为字典"""
        msg = HandoffMessage(
            source_model="claude",
            target_model="gemini",
            task_summary="Write code",
            timestamp=datetime.now().isoformat()
        )
        
        data = msg.to_dict()
        assert isinstance(data, dict)
        assert 'source_model' in data
        assert 'target_model' in data
        assert 'task' in data
        assert 'context' in data
    
    @pytest.mark.unit
    def test_to_prompt(self):
        """测试转换为prompt"""
        msg = HandoffMessage(
            source_model="claude",
            target_model="gemini",
            task_summary="Write Python code",
            completed_steps=["Analyzed requirements"],
            pending_steps=["Write tests"],
            current_focus="Implementation"
        )
        
        prompt = msg.to_prompt()
        assert isinstance(prompt, str)
        assert "claude" in prompt
        assert "gemini" in prompt
        assert "Write Python code" in prompt


class TestSessionManager:
    """测试会话管理器"""
    
    @pytest.mark.unit
    def test_initialization(self):
        """测试初始化"""
        session = SessionManager()
        assert session.session_id is not None
        assert session.current_model is None
        assert len(session.model_history) == 0
    
    @pytest.mark.unit
    def test_set_current_model(self):
        """测试设置当前模型"""
        session = SessionManager()
        session.set_current_model("claude")
        
        assert session.current_model == "claude"
    
    @pytest.mark.unit
    def test_model_switching(self):
        """测试模型切换"""
        session = SessionManager()
        session.set_current_model("claude")
        session.set_current_model("gemini")
        
        assert session.current_model == "gemini"
        assert len(session.model_history) == 1
        assert session.model_history[0]['model'] == "claude"
    
    @pytest.mark.unit
    def test_add_turn(self):
        """测试添加对话轮次"""
        session = SessionManager()
        session.add_turn("user", "Write code", model="claude")
        
        assert session.current_model == "claude"
        assert len(session.summarizer.recent_turns) == 1
    
    @pytest.mark.unit
    def test_update_task_state(self):
        """测试更新任务状态"""
        session = SessionManager()
        session.update_task_state(
            summary="Write Python code",
            completed=["Analyzed requirements"],
            pending=["Write tests"],
            focus="Implementation"
        )
        
        assert session.task_state['summary'] == "Write Python code"
        assert len(session.task_state['completed']) == 1
        assert len(session.task_state['pending']) == 1
        assert session.task_state['focus'] == "Implementation"
    
    @pytest.mark.unit
    def test_create_handoff(self):
        """测试创建切换消息"""
        session = SessionManager()
        session.update_task_state(summary="Write code")
        session.add_turn("user", "Write Python code", model="claude")
        
        handoff = session.create_handoff("claude", "gemini")
        
        assert isinstance(handoff, HandoffMessage)
        assert handoff.source_model == "claude"
        assert handoff.target_model == "gemini"
    
    @pytest.mark.unit
    def test_get_context_for_model(self):
        """测试获取模型上下文"""
        session = SessionManager()
        session.add_turn("user", "Write code", model="claude")
        
        # 同一模型
        context1 = session.get_context_for_model("claude")
        assert isinstance(context1, str)
        
        # 切换模型
        context2 = session.get_context_for_model("gemini")
        assert isinstance(context2, str)
        assert "claude" in context2.lower()  # 应该提到源模型
    
    @pytest.mark.unit
    def test_get_stats(self):
        """测试获取统计信息"""
        session = SessionManager()
        session.add_turn("user", "Write code", model="claude")
        
        stats = session.get_stats()
        assert 'session_id' in stats
        assert 'current_model' in stats
        assert 'models_used' in stats
        assert 'compression' in stats
    
    @pytest.mark.unit
    def test_save_and_load_session(self, tmp_path):
        """测试保存和加载会话"""
        # 创建会话
        session1 = SessionManager(session_id="test_session")
        session1.add_turn("user", "Write code", model="claude")
        session1.update_task_state(summary="Test task")
        
        # 保存
        save_path = tmp_path / "session.json"
        session1.save_session(str(save_path))
        
        # 加载
        session2 = SessionManager.load_session(str(save_path))
        
        assert session2.session_id == "test_session"
        assert session2.current_model == "claude"
        assert len(session2.summarizer.recent_turns) == 1


class TestCompression:
    """测试上下文压缩"""
    
    @pytest.mark.unit
    def test_compression_reduces_size(self):
        """测试压缩减少大小"""
        summarizer = ProgressiveSummarizer(max_recent_turns=2, compression_threshold=100)
        
        # 添加大量内容
        for i in range(10):
            summarizer.add_turn("user", f"This is a long message number {i} " * 10)
        
        # 应该触发压缩
        assert len(summarizer.recent_turns) <= 2
        assert summarizer.rolling_summary != ""
    
    @pytest.mark.unit
    def test_compression_preserves_recent(self):
        """测试压缩保留最近内容"""
        summarizer = ProgressiveSummarizer(max_recent_turns=3)
        
        messages = [f"Message {i}" for i in range(10)]
        for msg in messages:
            summarizer.add_turn("user", msg)
        
        # 最近的消息应该保留
        recent_contents = [t['content'] for t in summarizer.recent_turns]
        assert "Message 9" in recent_contents or "Message 8" in recent_contents


class TestEdgeCases:
    """测试边界情况"""
    
    @pytest.mark.unit
    def test_empty_session(self):
        """测试空会话"""
        session = SessionManager()
        stats = session.get_stats()
        
        assert stats['current_model'] is None
        assert len(stats['models_used']) == 1  # [None]
    
    @pytest.mark.unit
    def test_very_long_content(self):
        """测试超长内容"""
        summarizer = ProgressiveSummarizer()
        long_content = "word " * 10000
        summarizer.add_turn("user", long_content)
        
        # 应该不崩溃
        context = summarizer.get_compressed_context()
        assert isinstance(context, str)
    
    @pytest.mark.unit
    def test_special_characters(self):
        """测试特殊字符"""
        summarizer = ProgressiveSummarizer()
        content = "你好 🎉 <script>alert('xss')</script>"
        summarizer.add_turn("user", content)
        
        # 应该正确处理
        context = summarizer.get_compressed_context()
        assert content in context
