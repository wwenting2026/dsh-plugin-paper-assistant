# 开发与运行说明

## 安装与配置

[返回快速开始](../README.md#快速开始)。独立运行和 DSH 共用 8501 端口，选择一种启动方式。

- 本地目录模式下，默认读取插件目录下的 `.venv` 和 `.env`。Git 安装生成独立副本，桌面项目里的配置不会自动复制过去。将系统用户变量 `PAPER_PYTHON` 指向已安装依赖的解释器绝对路径，并在 DSH 能读取的环境中配置 `DEEPSEEK_API_KEY`，完全退出后再启动 DSH。
- 切换 OpenAI 时设置 `MODEL_PROVIDER=openai` 和 `OPENAI_API_KEY`。支持各自的 `*_MODEL` 与 `*_BASE_URL`。通用 `BASE_URL` 优先，只使用可信服务。密钥不要写进源码或提交记录。
- 每篇最多 50 MB、600 页，同名导入覆盖旧版。自动模式优先 PyMuPDF，全文空白时尝试 Marker。双栏错序可手动切换。可选安装命令为 `python -m pip install "marker-pdf>=1,<2"`，请在目标虚拟环境执行并核对模型许可。
- 问答选 1–12 篇，综述选 2–12 篇。页码从 PDF 第 1 页起算。会话数据不持久化，请及时导出。
- 若提示未声明组合包，请检查实际安装提交的根目录是否包含 [package.json](../package.json) 及 [cordis.patch.yml](../cordis.patch.yml)。仅有 manifest.json 无法注册 DSH 组合包。

## 模块与数据流

| 入口 | 分工 |
| --- | --- |
| package.json → cordis.patch.yml → harness.mjs | [DSH 组合包规范](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/develop/basic/publish.zh.md)用 dsh.bundle.patch 注册配置层，apply(ctx) 管理 Streamlit 子进程。 |
| manifest.json → plugin.py | 项目自定义 Python 调用约定。清单的版本与 npm 包版本分开记录。 |
| app.py → pdf_parser.py | Streamlit 负责选文与会话，解析器保留空页，避免后续引用错位。 |
| reading.py → prompts.py → model_client.py | 分批速读、合并五字段，按页核对笔记摘录，统一调用模型。 |
| rag.py | 页内重叠切块，在 Chroma 临时集合检索。追问参考最近两条同组问题。回答与综述须返回片段编号及连续摘录，综述还要核查选文覆盖。 |

ChatPDF 是交互参考。可选 Marker 通过 Python 接口调用。未采用 ChatPDF 源码派生声明。

## 离线测试

在仓库根目录运行：

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

| 测试 | 验证内容 |
| --- | --- |
| test_pdf | 空白页保留与损坏文件拒绝 |
| test_workspace | 速读卡片展示及四个功能页切换 |
| test_long | 长文尾部保留与分批合并 |
| test_invalid_card | 拒绝缺少字段的卡片 |
| test_search | Chroma 实际检索、单篇过滤与跨篇引用页码 |
| test_fake | 过滤虚构编号、摘录或手填页码 |
| test_note | Markdown 保留笔记来源 |
| test_timeout | 将模型超时转换为用户提示 |

PDF 和 Chroma 使用真实组件，模型回答和向量使用测试替身。通过测试不代表真实论文检索质量或用户效率已得到验证。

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

调用失败时检查返回对象中的 `error`。重复查询可复用同一个 `rag.Index` 实例。
