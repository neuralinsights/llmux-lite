"""pytest配置"""
import sys
from pathlib import Path

# 添加llmux-skill/scripts到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'llmux-skill' / 'scripts'))
