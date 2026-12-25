# 文献助手 · DeepSeek Harness 插件

帮准备组会、开题和综述的研究者把多篇 PDF 整理成速读卡片，再从回答里的**原文摘录和页码**回查证据。

![两篇睡眠研究的速读卡片，绿色突出数值，紫色突出结论](docs/images/reading.png)

*本地新版界面预览，使用模拟论文。仓库 1.0.3 的导航和配色略有不同。*

## 30 秒看懂它怎么用

组会上有人问：“这两篇论文，哪一种睡眠干预更有效？”一篇说注意力评分提高了 18.6%，另一篇说入睡时间缩短了 16 分钟。**两篇测量的指标不同，不能直接排出优劣。** 文献助手让你在下结论之前先核对研究对象、指标和出处。

| 操作 | 可以得到什么 |
| --- | --- |
| **速读**　导入两篇 PDF | 并排查看研究问题、方法、核心数据、结论和局限。 |
| **问答**　问“各自的主要指标是什么？” | 查看带文件名和 PDF 页码的回答，展开证据，核对原句。 |
| **笔记**　划选测量方法 | 自动分类并生成可编辑批注，例如“自报数据与设备记录应分开比较”。 |
| **综述**　输入“睡眠干预的评价方法” | 基于所选论文生成带引用的草稿，核查后导出 Markdown。 |

## 快速开始

在 Windows 上准备 Python 3.12，下载并解压仓库，在含有 `package.json` 的**根目录**打开 PowerShell。

1. 创建环境并安装依赖。

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. 在根目录新建 `.env`，写入以下两行。请勿提交密钥。

   ```dotenv
   MODEL_PROVIDER=deepseek
   DEEPSEEK_API_KEY=替换为自己的密钥
   ```

3. 选择一种启动方式，打开 [本机阅读页](http://127.0.0.1:8501)。

   - **DeepSeek Harness**　已配置 DSH CLI 时运行 `dsh plugin --profile desktop add .`，重启 DSH 并启用插件。
   - **直接体验**　运行 `.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1`。

首次使用可先导入一篇文字版 PDF，点击“生成五段式卡片”。首次问答需下载向量模型。通过 Git 安装时，另见 [解释器与密钥配置](docs/development.md#安装与配置)。

> **数据范围**　向量在本机生成。速读会分批发出全文，问答和综述会发送问题与检索片段，划选会发送摘录。仅处理有权交给服务商的内容。模型调用可能计费，关闭页面前请导出笔记。

## 复用了什么，自己做了什么

交互参考 [ChatPDF](https://www.chatpdf.com/) 的文档问答流程。解析、检索和界面复用开源组件，项目重点放在跨篇选文、证据回查和阅读流程衔接上。

- **读长文**　[PyMuPDF](https://github.com/pymupdf/PyMuPDF) 逐页提取，长文分批生成卡片，再合并去重。复杂版面可选用 [Marker](https://github.com/datalab-to/marker)，需单独安装。
- **找证据**　[FastEmbed](https://github.com/qdrant/fastembed) 在本地把问题和片段转换为向量，[Chroma](https://github.com/chroma-core/chroma) 按篇检索。给每篇分配候选名额，减少单篇长文占满结果的情况。
- **核对引用**　要求模型交回片段编号和原句。程序逐条校验，使用源文件元数据生成页码，过滤无法核验的论断。摘录存在仍可能被误读，需人工判断它是否支持结论。

## 当前状态

- ✅ **已完成**　四项核心功能、DSH 组合包本地安装与服务启停验证、8 项离线测试。当前通过 DSH 打开独立的 Streamlit 阅读页。
- 🔄 **计划中**　邀请 5 名研究生试用，记录核查耗时和引用支持率。优先增加原文跳转、笔记自动保存与首次启动诊断，后续计划接入 DSH 原生对话。

## 开发与许可

[架构、配置、Python 调用和测试](docs/development.md) · [插件入口](harness.mjs) · [检索与证据核查](rag.py) · [提示词](prompts.py)

本项目原创代码采用 [MIT 许可](LICENSE)。第三方组件、模型权重及服务分别适用各自的许可和条款。
