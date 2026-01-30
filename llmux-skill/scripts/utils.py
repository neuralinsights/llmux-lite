#!/usr/bin/env python3
"""
共享工具函数
提供输入验证、文件安全读取等功能
"""
import os
import sys
from pathlib import Path
from typing import Optional, List


# =============================================================================
# 输入验证
# =============================================================================

def validate_prompt(prompt: str, max_length: int = 10_000_000) -> str:
    """
    验证并清理prompt输入
    
    Args:
        prompt: 用户输入的prompt
        max_length: 最大长度限制（默认10MB）
    
    Returns:
        清理后的prompt
    
    Raises:
        ValueError: 如果prompt为空或过长
        TypeError: 如果prompt不是字符串
    """
    if not isinstance(prompt, str):
        raise TypeError(f"Prompt must be str, got {type(prompt).__name__}")
    
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty")
    
    if len(prompt) > max_length:
        raise ValueError(
            f"Prompt too long: {len(prompt):,} bytes > {max_length:,} bytes limit"
        )
    
    return prompt.strip()


def validate_file_path(
    path: str,
    allowed_extensions: Optional[List[str]] = None,
    max_size: int = 10_000_000
) -> Path:
    """
    验证文件路径安全性
    
    Args:
        path: 文件路径
        allowed_extensions: 允许的文件扩展名列表（如 ['.txt', '.md']）
        max_size: 最大文件大小（默认10MB）
    
    Returns:
        验证后的Path对象
    
    Raises:
        ValueError: 如果路径不安全或文件过大
        FileNotFoundError: 如果文件不存在
    """
    file_path = Path(path).resolve()
    
    # 检查文件是否存在
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    
    # 检查是否是文件（不是目录）
    if not file_path.is_file():
        raise ValueError(f"Path is not a file: {path}")
    
    # 检查路径遍历攻击（确保文件在允许的目录内）
    # 这里简化处理，实际应用中可以添加白名单目录
    try:
        file_path.relative_to(Path.cwd())
    except ValueError:
        # 文件不在当前工作目录下，检查是否在用户主目录
        try:
            file_path.relative_to(Path.home())
        except ValueError:
            raise ValueError(
                f"File path outside allowed directories: {path}"
            )
    
    # 检查文件扩展名
    if allowed_extensions:
        if file_path.suffix.lower() not in [ext.lower() for ext in allowed_extensions]:
            raise ValueError(
                f"File extension {file_path.suffix} not allowed. "
                f"Allowed: {', '.join(allowed_extensions)}"
            )
    
    # 检查文件大小
    file_size = file_path.stat().st_size
    if file_size > max_size:
        raise ValueError(
            f"File too large: {file_size:,} bytes > {max_size:,} bytes limit"
        )
    
    return file_path


def safe_read_file(path: str, max_size: int = 10_000_000) -> str:
    """
    安全地读取文件内容
    
    Args:
        path: 文件路径
        max_size: 最大文件大小（默认10MB）
    
    Returns:
        文件内容
    
    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 文件过大或路径不安全
        PermissionError: 无权限读取
        UnicodeDecodeError: 文件编码错误
    """
    file_path = validate_file_path(path, max_size=max_size)
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except PermissionError:
        raise PermissionError(f"Permission denied: {path}")
    except UnicodeDecodeError as e:
        raise UnicodeDecodeError(
            e.encoding, e.object, e.start, e.end,
            f"Failed to decode file {path}: {e.reason}"
        )


# =============================================================================
# 错误处理辅助函数
# =============================================================================

def handle_error(error: Exception, exit_code: int = 1) -> None:
    """
    统一的错误处理函数
    
    Args:
        error: 异常对象
        exit_code: 退出码
    """
    error_type = type(error).__name__
    error_msg = str(error)
    
    # 根据错误类型提供友好的错误消息
    if isinstance(error, ValueError):
        print(f"Error: Invalid input - {error_msg}", file=sys.stderr)
    elif isinstance(error, FileNotFoundError):
        print(f"Error: File not found - {error_msg}", file=sys.stderr)
    elif isinstance(error, PermissionError):
        print(f"Error: Permission denied - {error_msg}", file=sys.stderr)
    elif isinstance(error, TypeError):
        print(f"Error: Type error - {error_msg}", file=sys.stderr)
    elif isinstance(error, UnicodeDecodeError):
        print(f"Error: File encoding error - {error_msg}", file=sys.stderr)
    else:
        print(f"Error: {error_type} - {error_msg}", file=sys.stderr)
    
    sys.exit(exit_code)


# =============================================================================
# 环境变量辅助函数
# =============================================================================

def get_env_bool(key: str, default: bool = False) -> bool:
    """
    从环境变量读取布尔值
    
    Args:
        key: 环境变量名
        default: 默认值
    
    Returns:
        布尔值
    """
    value = os.getenv(key, str(default)).lower()
    return value in ('true', '1', 'yes', 'on')


def get_env_int(key: str, default: int = 0, min_val: Optional[int] = None, max_val: Optional[int] = None) -> int:
    """
    从环境变量读取整数值
    
    Args:
        key: 环境变量名
        default: 默认值
        min_val: 最小值
        max_val: 最大值
    
    Returns:
        整数值
    
    Raises:
        ValueError: 如果值不是有效整数或超出范围
    """
    value_str = os.getenv(key)
    if value_str is None:
        return default
    
    try:
        value = int(value_str)
    except ValueError:
        raise ValueError(f"Invalid integer value for {key}: {value_str}")
    
    if min_val is not None and value < min_val:
        raise ValueError(f"{key} value {value} < minimum {min_val}")
    
    if max_val is not None and value > max_val:
        raise ValueError(f"{key} value {value} > maximum {max_val}")
    
    return value
