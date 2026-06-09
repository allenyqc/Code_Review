# PEP 8 Quick Reference for Code Review RAG

来源建议：完整版请优先参考官方 PEP 8 页面 https://peps.python.org/pep-0008/

这份文档是为了第一阶段 RAG 检索而整理的摘要版，重点保留最容易在代码审查中命中的规则。

## PEP8-001 缩进

- 每一级缩进使用 4 个空格。
- 不要混用 tab 和 space。
- 续行应保持清晰对齐。

## PEP8-002 导入

- import 通常每行一个。
- 标准库、第三方库、本地模块应分组。
- import 语句放在文件顶部。

坏例子：

```python
import os, sys
```

好例子：

```python
import os
import sys
```

## PEP8-003 空白与运算符

- 二元运算符两侧通常保留一个空格。
- 不要在括号内侧加多余空格。
- 不要为了对齐而插入很多空格。

## PEP8-004 空行

- 顶层函数和类定义之间通常保留两个空行。
- 类中的方法定义之间通常保留一个空行。

## PEP8-005 命名约定

- 函数名、变量名使用 `snake_case`。
- 类名使用 `CapWords`。
- 常量使用 `UPPER_CASE_WITH_UNDERSCORES`。
- 避免使用含糊的名称，如 `l`、`O`、`I`。

坏例子：

```python
def CalculateTotal():
    pass

class usermanager:
    pass
```

好例子：

```python
def calculate_total():
    pass

class UserManager:
    pass
```

## PEP8-006 比较 None

- 与 `None` 比较时，推荐使用 `is` 或 `is not`。
- 不推荐写成 `== None` 或 `!= None`。

好例子：

```python
if item is None:
    return
```

## PEP8-007 行长度和可读性

- 行长度要控制在团队可读范围内。
- 复杂表达式需要拆行。
- 可读性优先于过度压缩代码。

## PEP8-008 注释

- 注释应解释“为什么”，而不是重复“做了什么”。
- 过期注释比没有注释更危险。

## PEP8-009 文档字符串

- 公共模块、类、函数建议写 docstring。
- docstring 应描述用途、输入、输出和副作用。

## PEP8-010 编程建议

- 不要写依赖 CPython 特定实现细节的代码。
- 使用 `if sequence:` 代替 `if len(sequence) != 0:` 的场景很多。
- 判断单例值时优先 `is` / `is not`。
- 不要直接用裸 `except:` 吞掉所有异常。

## 在 Code Review 中最常见的 PEP 8 结论模板

- 第 X 行函数名不是 `snake_case`。
- 第 X 行类名不是 `CapWords`。
- 第 X 行存在多个 import 写在同一行。
- 第 X 行使用 `== None` 或 `!= None`。
- 第 X 行空白风格影响可读性。
