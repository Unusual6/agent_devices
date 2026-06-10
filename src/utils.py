"""
工具函数模块：提供通用的工具函数

这个模块包含：
1. JSON解析工具：从LLM响应中提取和解析JSON内容
"""

import json
import re
from typing import Dict, Any

# from src.library.raga_kit.logging.factory import logger_for

# _logger = logger_for(__name__)


class JSONParseError(Exception):
    """JSON解析失败时抛出的自定义异常"""

    def __init__(self, message: str, original_content: str = "", original_error: Exception = None):
        """
        初始化JSON解析异常
        
        Args:
            message: 错误描述信息
            original_content: 原始内容（用于调试）
            original_error: 原始异常对象
        """
        super().__init__(message)
        self.original_content = original_content
        self.original_error = original_error


def parse_json_from_response(content: str) -> Dict[str, Any]:
    """
    从LLM响应中提取并解析JSON内容
    
    这个函数支持以下几种格式：
    1. 包含在 ```json ... ``` 代码块中的JSON
    2. 包含在 ``` ... ``` 代码块中的JSON（无json标记）
    3. 纯JSON字符串
    
    Args:
        content: LLM返回的响应内容
        
    Returns:
        Dict[str, Any]: 解析后的JSON对象（字典）
        
    Raises:
        JSONParseError: 当无法解析JSON时抛出，包含详细的错误信息
        
    Examples:
        >>> content = '```json\\n{"key": "value"}\\n```'
        >>> result = parse_json_from_response(content)
        >>> print(result)
        {'key': 'value'}
        
        >>> content = '{"key": "value"}'
        >>> result = parse_json_from_response(content)
        >>> print(result)
        {'key': 'value'}
    """
    if not content or not isinstance(content, str):
        raise JSONParseError(
            "输入内容为空或不是字符串类型",
            original_content=str(content)
        )

    # 去除首尾空白
    content = content.strip()

    # 尝试提取JSON内容
    json_str = None

    # 方法1: 尝试从 ```json ... ``` 代码块中提取
    if "```json" in content:
        json_match = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)

    # 方法2: 尝试从 ``` ... ``` 代码块中提取（无json标记）
    elif "```" in content:
        json_match = re.search(r"```\s*(.*?)\s*```", content, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)

    # 方法3: 直接使用原始内容
    else:
        json_str = content

    # 如果没有提取到内容，使用原始内容
    if json_str is None:
        json_str = content

    # 尝试解析JSON
    try:
        result = json.loads(json_str)

        # 确保返回的是字典类型
        if not isinstance(result, dict):
            raise JSONParseError(
                f"解析结果不是字典类型，而是 {type(result).__name__}",
                original_content=content[:500]
            )

        return result

    except json.JSONDecodeError as e:
        # JSON解析失败，抛出详细的错误信息
        error_msg = f"JSON解析失败: {str(e)}"

        # 提供更多上下文信息
        if len(json_str) > 200:
            preview = json_str[:100] + "..." + json_str[-100:]
        else:
            preview = json_str

        raise JSONParseError(
            f"{error_msg}\n尝试解析的内容预览: {preview}",
            original_content=content,
            original_error=e
        )


def print_curation_response(response: Any, thread_id: str):
    """
    打印模型响应信息，包括模型名称、token数量和当前线程ID

    Args:
        response: LLM的响应对象（如AIMessage）
        thread_id: 线程ID
    """
    # Initialize variables
    if not thread_id:
        thread_id = "unknown"

    # Create log data dictionary
    log_data = {
        "type": "Curation Response Info",
        "total_tokens": response.get('total_tokens', 0),
        "prompt_tokens": response.get('prompt_tokens', 0),
        "completion_tokens": response.get('completion_tokens', 0),
        "thread_id": thread_id
    }

    # Log as compact JSON string
    # _logger.info(f"Curation Monitoring:{json.dumps(log_data, separators=(',', ':'), ensure_ascii=False)}")
