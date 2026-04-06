#!/usr/bin/env python3
"""Test JSON repair function."""
import re
import json

def repair_json_string(response: str) -> str:
    """Repair common JSON issues like unescaped newlines in strings."""
    # First, try to extract JSON from the response if it contains extra text
    json_match = re.search(r'\{.*\}', response, re.DOTALL)
    if json_match:
        response = json_match.group(0)

    # Fix trailing extra closing braces
    while response.endswith('}}') and not response.endswith('"}}'):
        response = response[:-1]

    # Fix unescaped newlines within string values
    result = []
    in_string = False
    escaped = False
    i = 0
    while i < len(response):
        char = response[i]
        if escaped:
            result.append(char)
            escaped = False
        elif char == '\\':
            result.append(char)
            escaped = True
        elif char == '"' and not escaped:
            in_string = not in_string
            result.append(char)
        elif char == '\n' and in_string:
            result.append('\\n')
        elif char == '\r' and in_string:
            result.append('')
        else:
            result.append(char)
        i += 1
    return ''.join(result)

# Test with the actual AI response (with Chinese quotes that need escaping)
test_response = '{"background_story": "Test story with simple text.", "core_values": "value1 > value2"}'

print('输入:')
print(repr(test_response))
print()

repaired = repair_json_string(test_response)
print('修复后:')
print(repr(repaired))
print()

try:
    data = json.loads(repaired)
    print('JSON 解析成功!')
    print(f'background_story: {data.get("background_story", "")}')
except json.JSONDecodeError as e:
    print(f'JSON 解析失败：{e}')
    print(f'Error at position: {e.pos}')

# Test with Chinese quotes that need escaping
test_response2 = '{"background_story": "她说：\'你好\'。", "core_values": "value1"}'
print()
print('测试 2 (带引号):')
print(repr(test_response2))

repaired2 = repair_json_string(test_response2)
print('修复后:')
print(repr(repaired2))

try:
    data2 = json.loads(repaired2)
    print('JSON 解析成功!')
except json.JSONDecodeError as e:
    print(f'JSON 解析失败：{e}')
    print(f'Error at position: {e.pos}')
    print(f'Context: {repr(repaired2[max(0, e.pos-20):e.pos+20])}')
