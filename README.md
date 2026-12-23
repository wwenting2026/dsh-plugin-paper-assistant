# 文献助手

在本机阅读 PDF，生成五段式速读卡片、跨篇问答、阅读笔记和综述草稿。支持 DeepSeek 和 OpenAI。

**当前版本 1.0.3** 支持独立运行，也可以由 DeepSeek Harness（DSH）启动。两种方式都在浏览器中打开 [文献助手](http://127.0.0.1:8501)。目前还不能在 DSH 对话框里直接调用这四项功能。

## 功能

| 功能 | 使用方式 |
| --- | --- |
| 文献速读 | 按研究问题、方法、核心数据、结论和局限整理卡片，可并排对比多篇论文。 |
| 文献问答 | 选择 1 至 12 篇论文提问，展开原文摘录，核对文献名和 PDF 页码。 |
| 阅读笔记 | 在提取的原文中划选句子，生成分类和可编辑批注，导出 Markdown。 |
| 综述草稿 | 选择 2 至 12 篇论文并输入主题，核对引用后下载草稿。 |

## Windows 快速开始

准备 Python 3.12。下载并解压仓库，或使用 Git 克隆。打开同时包含 `package.json`、`harness.mjs` 和 `app.py` 的目录，在该目录中启动 PowerShell。

### 1. 安装 Python 依赖

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. 配置模型

在项目目录中创建纯文本文件 `.env`，确认文件名没有附加 `.txt`。已有配置时只编辑所需字段。

```dotenv
MODEL_PROVIDER=deepseek
DEEPSEEK_API_KEY=请替换为自己的密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
API_TIMEOUT=90
```

使用 OpenAI 时，将 `MODEL_PROVIDER` 改为 `openai`，并填写 `OPENAI_API_KEY`。可选填 `OPENAI_MODEL` 和 `OPENAI_BASE_URL`。系统环境变量优先于同名文件配置，通用 `BASE_URL` 会覆盖供应商地址。只使用可信服务，修改配置后重启应用。

**不要上传或提交 `.env`。** 使用 Git 时请确认已将 `.env` 和 `.venv/` 加入忽略列表。

### 3. 选择一种启动方式

**独立运行**　双击 `start.bat`，或执行以下命令。

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

**通过 DeepSeek Harness 启动**　先关闭手动启动的 Streamlit，避免占用同一个端口。已安装 DSH 命令行时，可在项目根目录使用本地目录安装。

```powershell
dsh plugin --profile desktop add .
```

如果从 DSH 插件管理器安装 Git 仓库，可填写以下地址。

```text
https://github.com/wwenting2026/dsh-plugin-paper-assistant
```

Git 安装的副本不包含本地虚拟环境或密钥。请在启动 DSH 前配置其进程可读取的环境变量。将 `PAPER_PYTHON` 设为第 1 步创建的 Python 解释器绝对路径，并配置 `DEEPSEEK_API_KEY`。可在原项目目录执行以下命令查看解释器路径。

```powershell
(Resolve-Path .\.venv\Scripts\python.exe).Path
```

完全退出并重新打开 DSH，启用插件后访问 <http://127.0.0.1:8501>。首次使用时，建议先导入一篇可公开分享的文字版 PDF，点击“生成五段式卡片”。

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 提示“这个包没有声明组合包” | 查看实际安装版本的 [package.json](./package.json)，确认根目录有 `dsh.bundle.patch` 指向的 [cordis.patch.yml](./cordis.patch.yml)。如果安装了旧提交，先对照 Git 提交号，再更新插件。 |
| 提示创建虚拟环境或设置 PAPER_PYTHON | 检查解释器路径是否指向已安装项目依赖的 Python 可执行文件。 |
| 页面打不开 | 确认插件已启用，且没有其他服务占用 8501 端口。 |
| 扫描件或双栏 PDF 提取异常 | 在虚拟环境中另装 `marker-pdf`，切换到 marker 模式后重新导入。模型下载和逐页识别需要额外时间与内存。 |

## 数据与引用

- 每篇 PDF 最多 50 MB、600 页。同名文件会替换旧版。笔记保存在当前会话中，刷新或关闭页面前请先导出。
- 向量在本机生成，首次检索需联网下载 FastEmbed 模型。速读会分批发送全文，问答和综述会发送问题及检索片段，划选笔记会发送所选文字。请确认有权向模型服务提供这些内容，调用可能产生费用。
- 引用按 PDF 物理页码从 1 开始计数，可能与印刷页码不同。程序会核对摘录是否存在，仍需人工判断摘录能否支持结论。

## 开发与测试

DSH 通过 [组合包声明](./package.json) 和 [配置补丁](./cordis.patch.yml) 加载 [harness.mjs](./harness.mjs)。入口使用 `apply(ctx)` 管理 Streamlit 的启动与关闭。详见 [DSH 组合包规范](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/publish.zh.md)。

## Python 调用

```python
from pathlib import Path
from plugin import main

files = [(p.name, p.read_bytes()) for p in Path("papers").glob("*.pdf")]
print(main("read", files))
print(main("ask", files, question="主要终点是什么？"))
print(main("review", files, question="干预措施的效果和研究局限"))
result = main("note", files[:1], page=1, quote="替换为第一页的一段连续原文")
if "note" in result:
    print(main("export", notes=[result["note"]]))
```

失败返回 error。重复检索可以传入同一个 rag.Index 实例。运行 `.\.venv\Scripts\python.exe -m unittest -v`，测试用本地向量替身与模拟模型，无 API 费用。
