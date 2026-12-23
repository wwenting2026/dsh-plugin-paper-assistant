"""Python 插件入口，直接接收 PDF 字节，不从外部参数读取任意路径。"""
from model_client import AssistantError, ModelClient
from pdf_parser import parse_pdf
from reading import card, make_note, markdown
from rag import Index, answer


def main(action, files=(), *, question="", page=1, quote="", notes=(), mode="auto",
         client=None, index=None):
    """files 为 (文件名, bytes) 序列，返回可 JSON 序列化的结果或错误。"""
    try:
        if action == "export":
            return {"markdown": markdown(notes)}
        if action not in ("read", "ask", "review", "note"):
            raise AssistantError("未知操作。")
        papers = [parse_pdf(raw, name, mode) for name, raw in files]
        if not papers or (action == "note" and len(papers) != 1):
            raise AssistantError("请上传文献，笔记操作每次限一篇。")
        client = client or ModelClient()
        if action == "read":
            return {"cards": [{"name": p.name, "card": card(client, p)} for p in papers]}
        if action == "note":
            return {"note": make_note(client, papers[0], page, quote)}
        return answer(client, index or Index(), papers, question, review=action == "review")
    except AssistantError as exc:
        return {"error": str(exc)}
    except Exception:
        return {"error": "操作失败，请检查输入结构和依赖版本。"}
