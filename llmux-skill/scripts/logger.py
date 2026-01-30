#!/usr/bin/env python3
"""
共享日志配置模块
提供结构化日志、文件轮转等功能
"""
import logging
import logging.handlers
import os
import sys
from pathlib import Path
from typing import Optional


# =============================================================================
# 日志配置
# =============================================================================

def setup_logger(
    name: str,
    level: Optional[str] = None,
    log_to_file: bool = True,
    log_dir: Optional[Path] = None
) -> logging.Logger:
    """
    配置并返回logger实例
    
    Args:
        name: Logger名称（通常使用__name__）
        level: 日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
        log_to_file: 是否记录到文件
        log_dir: 日志目录（默认~/.llmux/logs）
    
    Returns:
        配置好的Logger实例
    """
    # 从环境变量读取日志级别
    if level is None:
        level = os.getenv('LLMUX_LOG_LEVEL', 'INFO').upper()
    
    # 验证日志级别
    valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    if level not in valid_levels:
        level = 'INFO'
    
    # 创建logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level))
    
    # 避免重复添加handler
    if logger.handlers:
        return logger
    
    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台处理器（只显示INFO及以上）
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器（记录所有级别）
    if log_to_file:
        if log_dir is None:
            log_dir = Path.home() / '.llmux' / 'logs'
        
        # 创建日志目录
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # 使用RotatingFileHandler实现日志轮转
        log_file = log_dir / f'{name}.log'
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10_000_000,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    获取已配置的logger，如果不存在则创建
    
    Args:
        name: Logger名称
    
    Returns:
        Logger实例
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name)
    return logger


# =============================================================================
# 日志辅助函数
# =============================================================================

def log_function_call(logger: logging.Logger, func_name: str, **kwargs):
    """
    记录函数调用
    
    Args:
        logger: Logger实例
        func_name: 函数名
        **kwargs: 函数参数
    """
    # 过滤敏感信息
    safe_kwargs = {}
    for key, value in kwargs.items():
        if key.lower() in ['password', 'token', 'key', 'secret', 'api_key']:
            safe_kwargs[key] = '***REDACTED***'
        elif isinstance(value, str) and len(value) > 100:
            safe_kwargs[key] = f"{value[:100]}... ({len(value)} chars)"
        else:
            safe_kwargs[key] = value
    
    logger.debug(f"Calling {func_name} with args: {safe_kwargs}")


def log_performance(logger: logging.Logger, operation: str, duration_ms: float):
    """
    记录性能指标
    
    Args:
        logger: Logger实例
        operation: 操作名称
        duration_ms: 持续时间（毫秒）
    """
    if duration_ms > 1000:
        logger.warning(f"Slow operation: {operation} took {duration_ms:.2f}ms")
    else:
        logger.debug(f"Performance: {operation} took {duration_ms:.2f}ms")


def log_pii_detection(logger: logging.Logger, pii_type: str, count: int, severity: str):
    """
    记录PII检测
    
    Args:
        logger: Logger实例
        pii_type: PII类型
        count: 检测到的数量
        severity: 严重性级别
    """
    if severity in ['critical', 'high']:
        logger.warning(f"PII detected: {pii_type} (count: {count}, severity: {severity})")
    else:
        logger.info(f"PII detected: {pii_type} (count: {count}, severity: {severity})")


def log_routing_decision(
    logger: logging.Logger,
    task_type: str,
    provider: str,
    model: str,
    reason: str
):
    """
    记录路由决策
    
    Args:
        logger: Logger实例
        task_type: 任务类型
        provider: 提供商
        model: 模型
        reason: 决策原因
    """
    logger.info(
        f"Routing decision: task={task_type}, provider={provider}, "
        f"model={model}, reason={reason}"
    )


# =============================================================================
# 示例用法
# =============================================================================

if __name__ == '__main__':
    # 创建logger
    logger = setup_logger('test', level='DEBUG')
    
    # 测试不同级别的日志
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    logger.critical("This is a critical message")
    
    # 测试辅助函数
    log_function_call(logger, 'analyze_prompt', prompt='Test prompt', api_key='secret123')
    log_performance(logger, 'analyze_prompt', 1500.5)
    log_pii_detection(logger, 'SSN', 1, 'critical')
    log_routing_decision(logger, 'code', 'claude', 'claude-sonnet-4', 'Best for code tasks')
    
    print("\nLog file location: ~/.llmux/logs/test.log")
