# Code Review Agent Phase 1

这是一个第一阶段的最小可运行版本：

- 输入一段 Python 代码
- 从本地知识库检索 PEP 8 规则和常见 Python bug pattern
- 先用 AST 做静态规则初筛，再使用 OpenAI + LangChain + FAISS 输出具体问题、原因、建议修复方式和代码位置

## 1. 项目结构

```text
Code Review/
├── .env.example
├── requirements.txt
├── kb/
│   ├── pep8_quick_reference.md
│   └── python_bug_patterns.md
├── samples/
│   └── bad_sample.py
└── src/
    ├── ast_rules.py
    ├── analyze_code.py
    ├── build_vector_store.py
    └── rag_utils.py
```

## 2. 环境准备

建议 Python 版本使用 `3.10+`。

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
cp .env.example .env
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
copy .env.example .env
```

然后把 `.env` 里的 `OPENAI_API_KEY` 改成你的 OpenAI API Key。

## 3. 知识库准备

本项目内置了两份知识库：

- `kb/pep8_quick_reference.md`
  - 我整理的 PEP 8 常用规则摘要，适合第一阶段 RAG 使用。
- `kb/python_bug_patterns.md`
  - 25 条常见 Python bug pattern，包含问题描述、风险、检测线索和修复建议。

如果你想放入完整版官方 PEP 8 文本，推荐从官方页面下载或复制保存：

- 官方页面：https://peps.python.org/pep-0008/
- 历史 txt 来源通常可在 CPython / PEP 仓库中找到 `pep-0008.txt`

第一阶段不建议一开始就塞入太长的原文，摘要版更容易命中和解释。

## 4. 第一步：构建向量库

```bash
python src/build_vector_store.py
```

这一步在做什么：

- 读取 `kb/` 目录下的知识库文件
- 切分成适合检索的小块
- 用 OpenAI Embedding 生成向量
- 存到本地 `vector_store/` 目录

成功后你会看到类似输出：

```text
Loaded 2 knowledge files
Split into XX chunks
Saved vector store to ./vector_store
```

## 5. 第二步：分析代码

分析示例代码：

```bash
python src/analyze_code.py --file samples/bad_sample.py
```

分析你自己的代码：

```bash
python src/analyze_code.py --file /你的/代码路径/example.py
```

这一步在做什么：

- 先用 AST 扫描高置信度静态问题
- 读取 Python 代码并自动加上行号
- 用代码内容去检索最相关的规则和 bug pattern
- 把“代码 + 检索到的知识 + AST 结果”一起交给 OpenAI 模型
- 要求模型只输出有证据的问题分析

## 6. 输出示例

输出包含：

- 概要总结
- AST 命中的高置信度问题
- 具体问题列表
- 每个问题对应的行号
- 严重级别
- 为什么是问题
- 如何修改
- 这条判断来自哪段知识库

## 7. 每个脚本的职责

### `src/rag_utils.py`

公共工具函数：

- 读取环境变量
- 加载知识库文件
- 创建 Embedding 和 LLM
- 给代码加行号
- 加载本地 FAISS 向量库

### `src/ast_rules.py`

静态规则分析模块：

- 使用 Python AST 解析代码
- 检查可变默认参数、危险动态执行、异常捕获过宽等规则
- 输出高置信度问题和行号

### `src/build_vector_store.py`

离线索引脚本：

- 把 Markdown 文档变成 `Document`
- 切分后写入 FAISS

### `src/analyze_code.py`

主分析入口：

- 先运行 AST 静态规则扫描
- 检索知识
- 构造 Prompt
- 调用 OpenAI
- 合并 AST 与模型结果
- 解析 JSON 结果
- 终端里格式化输出

## 8. 验收方法

满足你的验收标准，建议按这个顺序验证：

1. 先运行 `python src/build_vector_store.py`
2. 再运行 `python src/analyze_code.py --file samples/bad_sample.py`
3. 观察是否至少找出 2 到 3 个真实问题

如果你之前已经用 Google 版本跑过，切换到 OpenAI 后请先删除旧的 `vector_store/`，再重新执行构建：

```bash
rm -rf vector_store
python src/build_vector_store.py
```

正常情况下，这个示例代码至少应该能命中这些问题中的多个：

- 可变默认参数
- `None` 被继续下标访问
- 除零风险
- 可能使用未定义变量
- PEP 8 命名不规范
- 多个 import 写在同一行

## 9. 下一阶段可以怎么升级

你做完第一阶段后，可以继续演进：

- 引入 AST 分析，先做静态规则初筛，再交给 RAG 解释
- 增加 JSON Schema 输出，方便对接前端
- 接入目录级代码扫描，不只分析单文件
- 增加更多规范文档，比如安全规则、性能规则、项目内部规范
- 把输出改造成“问题 + 修复 patch 建议”
