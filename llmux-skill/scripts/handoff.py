#!/usr/bin/env python3
"""
LLMux-Lite Multi-Model Handoff Protocol
Enables efficient context sharing between different AI models.

Features:
- Progressive summarization (Factory pattern)
- Token-efficient context compression
- Structured handoff messages
- Decision tracking

Usage:
    from handoff import SessionManager

    session = SessionManager()
    session.add_turn("user", "Write Python code")
    session.add_turn("assistant", "Here's the code...")

    # When switching models
    handoff = session.create_handoff("claude", "gemini")
    print(handoff)
"""

import json
import sys
import argparse
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

# =============================================================================
# PROGRESSIVE SUMMARIZER
# =============================================================================

@dataclass
class ProgressiveSummarizer:
    """
    Factory-pattern progressive summarization.
    Maintains a rolling summary + recent turns for token efficiency.

    Based on: https://factory.ai/news/compressing-context
    """

    max_recent_turns: int = 4
    max_summary_tokens: int = 500
    compression_threshold: int = 3000

    rolling_summary: str = ""
    recent_turns: List[Dict] = field(default_factory=list)
    key_decisions: List[str] = field(default_factory=list)
    key_artifacts: List[str] = field(default_factory=list)
    errors_encountered: List[str] = field(default_factory=list)

    def add_turn(self, role: str, content: str, metadata: Optional[Dict] = None):
        """Add a conversation turn."""
        turn = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {},
        }
        self.recent_turns.append(turn)

        # Extract key information
        self._extract_key_info(content)

        # Check if compression needed
        if self._estimate_tokens() > self.compression_threshold:
            self._compress()

    def _extract_key_info(self, content: str):
        """Extract decisions, artifacts, and errors from content."""
        content_lower = content.lower()

        # Extract decisions
        decision_keywords = ["决定", "选择", "使用", "采用", "decide", "choose", "use", "adopt"]
        for sentence in content.replace("。", ".").replace("！", ".").split("."):
            if any(kw in sentence.lower() for kw in decision_keywords):
                self.key_decisions.append(sentence.strip()[:150])

        # Extract artifacts (code files, outputs)
        if "```" in content:
            # Count code blocks
            code_blocks = content.count("```") // 2
            self.key_artifacts.append(f"[CODE] {code_blocks} code block(s) generated")

        # Extract errors
        error_keywords = ["error", "错误", "失败", "exception", "fail"]
        if any(kw in content_lower for kw in error_keywords):
            for sentence in content.replace("。", ".").split("."):
                if any(kw in sentence.lower() for kw in error_keywords):
                    self.errors_encountered.append(sentence.strip()[:100])

    def _estimate_tokens(self) -> int:
        """Estimate current token count (rough: 1 word ≈ 1.3 tokens)."""
        summary_words = len(self.rolling_summary.split())
        recent_words = sum(len(t["content"].split()) for t in self.recent_turns)
        return int((summary_words + recent_words) * 1.3)

    def _compress(self):
        """Compress old turns into rolling summary."""
        if len(self.recent_turns) <= self.max_recent_turns:
            return

        # Split: keep recent N, compress the rest
        to_compress = self.recent_turns[:-self.max_recent_turns]
        self.recent_turns = self.recent_turns[-self.max_recent_turns:]

        # Build compression summary
        summary_parts = []

        for turn in to_compress:
            content = turn["content"]
            role = turn["role"]

            # Summarize based on role
            if role == "user":
                # Extract user intent
                if len(content) > 50:
                    summary_parts.append(f"[USER] {content[:50]}...")
            else:
                # Extract assistant actions
                if "```" in content:
                    summary_parts.append("[ASSISTANT] Generated code")
                elif len(content) > 100:
                    summary_parts.append(f"[ASSISTANT] {content[:50]}...")

        # Merge into rolling summary
        if summary_parts:
            new_part = " | ".join(summary_parts)
            if self.rolling_summary:
                self.rolling_summary = f"{self.rolling_summary} || {new_part}"
            else:
                self.rolling_summary = new_part

        # Trim summary if too long
        summary_words = self.rolling_summary.split()
        if len(summary_words) > self.max_summary_tokens:
            self.rolling_summary = " ".join(summary_words[-self.max_summary_tokens:])

    def get_compressed_context(self) -> str:
        """Get token-efficient context representation."""
        parts = []

        if self.rolling_summary:
            parts.append(f"[历史摘要] {self.rolling_summary}")

        if self.key_decisions:
            decisions = "; ".join(self.key_decisions[-3:])
            parts.append(f"[关键决策] {decisions}")

        if self.errors_encountered:
            errors = "; ".join(self.errors_encountered[-2:])
            parts.append(f"[遇到问题] {errors}")

        # Recent turns (full)
        for turn in self.recent_turns:
            role_marker = "👤" if turn["role"] == "user" else "🤖"
            content = turn["content"]
            if len(content) > 500:
                content = content[:500] + "..."
            parts.append(f"{role_marker} {content}")

        return "\n\n".join(parts)

    def get_stats(self) -> Dict:
        """Get compression statistics."""
        return {
            "total_turns": len(self.recent_turns),
            "summary_tokens": len(self.rolling_summary.split()),
            "recent_tokens": sum(len(t["content"].split()) for t in self.recent_turns),
            "decisions_tracked": len(self.key_decisions),
            "artifacts_tracked": len(self.key_artifacts),
            "errors_tracked": len(self.errors_encountered),
            "compression_ratio": self._calculate_compression_ratio(),
        }

    def _calculate_compression_ratio(self) -> float:
        """Calculate compression ratio."""
        if not self.rolling_summary:
            return 1.0
        # Rough estimate: assume original was 5x current
        current = self._estimate_tokens()
        estimated_original = current * 3  # Conservative estimate
        return round(current / max(estimated_original, 1), 2)


# =============================================================================
# HANDOFF PROTOCOL
# =============================================================================

@dataclass
class HandoffMessage:
    """Structured handoff message between models."""

    protocol_version: str = "1.0"
    source_model: str = ""
    target_model: str = ""
    timestamp: str = ""

    # Task state
    task_summary: str = ""
    completed_steps: List[str] = field(default_factory=list)
    pending_steps: List[str] = field(default_factory=list)
    current_focus: str = ""

    # Compressed context
    context_summary: str = ""
    key_decisions: List[str] = field(default_factory=list)
    key_artifacts: List[str] = field(default_factory=list)

    # Instructions for target
    target_instructions: str = ""

    def to_dict(self) -> Dict:
        return {
            "protocol_version": self.protocol_version,
            "source_model": self.source_model,
            "target_model": self.target_model,
            "timestamp": self.timestamp,
            "task": {
                "summary": self.task_summary,
                "completed": self.completed_steps,
                "pending": self.pending_steps,
                "focus": self.current_focus,
            },
            "context": {
                "summary": self.context_summary,
                "decisions": self.key_decisions,
                "artifacts": self.key_artifacts,
            },
            "instructions": self.target_instructions,
        }

    def to_prompt(self) -> str:
        """Convert to a prompt string for the target model."""
        parts = [
            "## Handoff Context",
            f"你正在接手来自 {self.source_model} 的任务。",
            "",
            f"### 任务概述",
            self.task_summary or "继续之前的工作",
            "",
        ]

        if self.completed_steps:
            parts.append("### 已完成")
            for step in self.completed_steps:
                parts.append(f"- ✅ {step}")
            parts.append("")

        if self.pending_steps:
            parts.append("### 待完成")
            for step in self.pending_steps:
                parts.append(f"- ⏳ {step}")
            parts.append("")

        if self.context_summary:
            parts.append("### 上下文摘要")
            parts.append(self.context_summary)
            parts.append("")

        if self.key_decisions:
            parts.append("### 关键决策")
            for decision in self.key_decisions[-5:]:
                parts.append(f"- {decision}")
            parts.append("")

        if self.target_instructions:
            parts.append("### 你的任务")
            parts.append(self.target_instructions)

        return "\n".join(parts)


# =============================================================================
# SESSION MANAGER
# =============================================================================

class SessionManager:
    """
    Manages multi-model conversation sessions with efficient context sharing.
    """

    MODEL_INSTRUCTIONS = {
        "claude": "你是高级开发专家。专注于代码质量、架构设计和问题解决。",
        "gemini": "你是代码审查专家。专注于安全性、性能和最佳实践。",
        "ollama": "你是隐私安全专家。处理敏感数据时确保不泄露任何 PII。",
        "codex": "你是代码生成专家。专注于高效、可维护的代码实现。",
    }

    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.summarizer = ProgressiveSummarizer()
        self.current_model = None
        self.model_history: List[Dict] = []
        self.task_state = {
            "summary": "",
            "completed": [],
            "pending": [],
            "focus": "",
        }

    def set_current_model(self, model: str):
        """Set the current active model."""
        if self.current_model and self.current_model != model:
            self.model_history.append({
                "model": self.current_model,
                "ended_at": datetime.now().isoformat(),
            })
        self.current_model = model

    def add_turn(self, role: str, content: str, model: Optional[str] = None):
        """Add a conversation turn."""
        if model:
            self.set_current_model(model)

        self.summarizer.add_turn(role, content, {"model": self.current_model})

    def update_task_state(
        self,
        summary: Optional[str] = None,
        completed: Optional[List[str]] = None,
        pending: Optional[List[str]] = None,
        focus: Optional[str] = None,
    ):
        """Update the task state."""
        if summary:
            self.task_state["summary"] = summary
        if completed:
            self.task_state["completed"].extend(completed)
        if pending:
            self.task_state["pending"] = pending
        if focus:
            self.task_state["focus"] = focus

    def create_handoff(self, source_model: str, target_model: str) -> HandoffMessage:
        """Create a handoff message for model switching."""

        handoff = HandoffMessage(
            source_model=source_model,
            target_model=target_model,
            timestamp=datetime.now().isoformat(),
            task_summary=self.task_state["summary"],
            completed_steps=self.task_state["completed"],
            pending_steps=self.task_state["pending"],
            current_focus=self.task_state["focus"],
            context_summary=self.summarizer.get_compressed_context(),
            key_decisions=self.summarizer.key_decisions[-5:],
            key_artifacts=self.summarizer.key_artifacts[-5:],
            target_instructions=self.MODEL_INSTRUCTIONS.get(
                target_model, "继续完成任务。"
            ),
        )

        return handoff

    def get_context_for_model(self, model: str) -> str:
        """Get optimized context for a specific model."""
        if self.current_model and self.current_model != model:
            # Model switching - create handoff
            handoff = self.create_handoff(self.current_model, model)
            self.set_current_model(model)
            return handoff.to_prompt()
        else:
            # Same model - return compressed context
            self.set_current_model(model)
            return self.summarizer.get_compressed_context()

    def get_stats(self) -> Dict:
        """Get session statistics."""
        return {
            "session_id": self.session_id,
            "current_model": self.current_model,
            "models_used": [h["model"] for h in self.model_history] + [self.current_model],
            "task_state": self.task_state,
            "compression": self.summarizer.get_stats(),
        }

    def save_session(self, path: Optional[str] = None):
        """Save session state to file."""
        path = path or f".llmux_session_{self.session_id}.json"

        state = {
            "session_id": self.session_id,
            "current_model": self.current_model,
            "model_history": self.model_history,
            "task_state": self.task_state,
            "summarizer": {
                "rolling_summary": self.summarizer.rolling_summary,
                "recent_turns": self.summarizer.recent_turns,
                "key_decisions": self.summarizer.key_decisions,
                "key_artifacts": self.summarizer.key_artifacts,
                "errors_encountered": self.summarizer.errors_encountered,
            },
        }

        Path(path).write_text(json.dumps(state, indent=2, ensure_ascii=False))
        return path

    @classmethod
    def load_session(cls, path: str) -> "SessionManager":
        """Load session from file."""
        state = json.loads(Path(path).read_text())

        session = cls(session_id=state["session_id"])
        session.current_model = state["current_model"]
        session.model_history = state["model_history"]
        session.task_state = state["task_state"]

        s = state["summarizer"]
        session.summarizer.rolling_summary = s["rolling_summary"]
        session.summarizer.recent_turns = s["recent_turns"]
        session.summarizer.key_decisions = s["key_decisions"]
        session.summarizer.key_artifacts = s["key_artifacts"]
        session.summarizer.errors_encountered = s["errors_encountered"]

        return session


# =============================================================================
# CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="LLMux-Lite Multi-Model Handoff Protocol",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create a new session
  python handoff.py --new-session --model claude

  # Add a turn
  python handoff.py --session session_id --add "user:Write Python code"

  # Create handoff
  python handoff.py --session session_id --handoff claude gemini

  # Get stats
  python handoff.py --session session_id --stats
        """
    )
    parser.add_argument("--new-session", action="store_true", help="Create new session")
    parser.add_argument("--session", type=str, help="Session ID or file path")
    parser.add_argument("--model", type=str, help="Set current model")
    parser.add_argument("--add", type=str, help="Add turn (format: role:content)")
    parser.add_argument("--handoff", nargs=2, metavar=("FROM", "TO"),
                       help="Create handoff from model A to model B")
    parser.add_argument("--stats", action="store_true", help="Show session stats")
    parser.add_argument("--save", type=str, help="Save session to file")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    # Create or load session
    if args.new_session:
        session = SessionManager()
        if args.model:
            session.set_current_model(args.model)
        print(f"Created session: {session.session_id}")
    elif args.session:
        if Path(args.session).exists():
            session = SessionManager.load_session(args.session)
        else:
            session = SessionManager(session_id=args.session)
    else:
        parser.print_help()
        return

    # Process commands
    if args.add:
        if ":" in args.add:
            role, content = args.add.split(":", 1)
            session.add_turn(role.strip(), content.strip())
            print(f"Added {role} turn")
        else:
            print("Error: Use format 'role:content'", file=sys.stderr)
            return

    if args.handoff:
        source, target = args.handoff
        handoff = session.create_handoff(source, target)

        if args.json:
            print(json.dumps(handoff.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(handoff.to_prompt())

    if args.stats:
        stats = session.get_stats()
        if args.json:
            print(json.dumps(stats, indent=2, ensure_ascii=False))
        else:
            print(f"\n{'='*50}")
            print(f"Session: {stats['session_id']}")
            print(f"Current Model: {stats['current_model']}")
            print(f"Models Used: {', '.join(stats['models_used'])}")
            print(f"\nCompression Stats:")
            for k, v in stats['compression'].items():
                print(f"  {k}: {v}")

    if args.save:
        path = session.save_session(args.save)
        print(f"Session saved to: {path}")


if __name__ == "__main__":
    main()
