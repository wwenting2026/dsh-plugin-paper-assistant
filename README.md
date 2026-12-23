# 文献助手

本地单用户版，推荐 Python 3.12。将 `.env.example` 复制为 `.env`，配置 DEEPSEEK_API_KEY。Windows 可双击 start.bat。命令行方式如下。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# 编辑 .env 后启动
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

打开 http://127.0.0.1:8501 。切换 OpenAI 时设置 MODEL_PROVIDER=openai 和 OPENAI_API_KEY。可分别设置两家的模型和 BASE_URL，通用 BASE_URL 的优先级最高，只应配置可信的兼容服务。修改后重启。密钥只保存在本地，环境变量优先。

## 目录

|文件|用途|
|---|---|
|app.py|Streamlit 入口、卡片对比、问答、划选与导出|
|model_client.py|模型切换、超时、错误与 JSON 校验|
|pdf_parser.py|PyMuPDF 逐页解析及可选 Marker|
|prompts.py|五段式、合并、问答、笔记和综述提示词|
|reading.py|长文分批、笔记与 Markdown|
|rag.py|FastEmbed、Chroma、证据核验|
|manifest.json、plugin.py|项目自定义清单与 Python 函数入口|
|harness.mjs、cordis.yml|DeepSeek Harness 本机启动适配|
|test_assistant.py|离线测试|

## 使用

1. 在侧栏选择文件后点击导入。每篇最大 50 MB、600 页，同名文件会替换旧版。默认 PyMuPDF，全文无文字时尝试 Marker。双栏、混合扫描件或顺序错误请切到 marker 重新导入。需先另装 `python -m pip install "marker-pdf>=1,<2"`，模型下载和逐页处理较耗资源。未安装时文字版 PDF 可正常用。
2. 速读会将整篇分批发送给模型并合并，长文会产生多次计费调用。表格、公式和 OCR 的提取结果需复核，未报告项保留为“未报告”。
3. 问答选 1 至 12 篇，首次使用 FastEmbed 需联网下载多语言模型。向量在本机生成，发送问题、最近两条同组问题和检索片段给模型。回答引用使用 PDF 物理页码，与印刷页码可能不同。程序核对摘录是否存在，无法判断论断是否符合原意。证据不足时可能拒答。检索只覆盖部分段落。
4. 阅读笔记中在提取的文本上划选，会自动发给模型生成分类和可编辑批注。也可粘贴本页原句。笔记按会话汇总，关闭或刷新前请下载 Markdown。勿上传无权发送给模型服务的材料。
5. 综述选 2 至 12 篇并输入主题，核对摘录后下载草稿。建议人工复核引用和研究间差异。会话重置后界面数据丢失，内存索引可能保留至进程退出。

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

## DeepSeek Harness

按 [官方开发示例](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/index.zh.md) 使用 Cordis 的 apply(ctx)。manifest.json 记录本项目的 Python 调用约定。Harness 适配器负责启动和关闭独立的 Streamlit 页面，未注册聊天工具。

安装 Python 依赖后，将 cordis.yml 中的 name 改为本机 harness.mjs 绝对路径，使用正斜杠。在已配置的 Harness 源码根目录运行 `pnpm dsh web --patch "C:/Users/wwent/Desktop/文献插件/cordis.yml"`，移动目录时同步调整命令。打开 8501 端口的本机页面，避免与手动启动的实例同时运行。可用 PAPER_PYTHON 指定解释器绝对路径。
