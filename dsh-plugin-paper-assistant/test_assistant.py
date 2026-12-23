"""离线回归测试，使用真实 PDF 和 Chroma，不请求远端模型。"""
import os
import unittest
from unittest.mock import Mock, patch
import numpy as np
import pymupdf
from openai import APITimeoutError

import prompts
from model_client import AssistantError, ModelClient
from pdf_parser import Paper, parse_pdf
from plugin import main
from rag import Index, REFUSAL, verify
from reading import card


def sample(body):
    """生成首页为空、第二页含实验句子的 PDF。"""
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.new_page().insert_text((72, 72), body)
        return pdf.tobytes()


class Encoder:
    """可复现的离线测试向量。"""

    def embed(self, texts):
        """用关键词模拟两维向量。"""
        for t in texts:
            yield np.array([1., float("trial" in t)])


class Tests(unittest.TestCase):
    """验证入口和关键边界。"""

    def setUp(self):
        """准备可区分的两篇文献。"""
        self.files = [("A.pdf", sample("trial included 42 adults.")),
                      ("B.pdf", sample("trial included 58 children."))]
        self.client = Mock()

    def test_pdf(self):
        """空白页保留且损坏文件被拒绝。"""
        p = parse_pdf(self.files[0][1], "A.pdf")
        self.assertEqual(p.pages, ("", "trial included 42 adults."))
        with self.assertRaises(AssistantError):
            parse_pdf(b"invalid", "bad.pdf")

    def test_workspace(self):
        """用 Streamlit 测试运行器切换四个功能页，确认卡片可展示。"""
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file("app.py", default_timeout=25).run()
        paper = parse_pdf(self.files[0][1], "A.pdf")
        app.session_state["papers"] = {paper.name: paper}
        app.session_state["cards"] = {paper.uid: dict.fromkeys(prompts.FIELDS, "示例")}
        app.run()
        self.assertEqual(len(app.text), 5)
        for view in ["文献问答", "阅读笔记", "综述草稿"]:
            app.radio[0].set_value(view).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)

    def test_long(self):
        """长文末尾必须被读取，并触发合并。"""
        self.client.ask.return_value = dict.fromkeys(prompts.FIELDS, "未报告")
        result = card(self.client, Paper("id", "a", ("x"*50000+"END",)))
        self.assertEqual(tuple(result), prompts.FIELDS)
        self.assertIn("END", str(self.client.ask.call_args_list))
        self.assertEqual(self.client.ask.call_args.args[0], prompts.MERGE)

    def test_invalid_card(self):
        """空 JSON 不能冒充有效卡片。"""
        self.client.ask.return_value = {}
        self.assertIn("error", main("read", self.files, client=self.client))

    def test_search(self):
        """实测跨篇、单篇过滤和综述引用页码。"""
        index = Index(Encoder())
        self.client.ask.side_effect = lambda prompt, data: {"claims": [
            {"text": "样本描述", "refs": [{"id": k, "quote": v["text"]}]}
            for k, v in data["evidence"].items()]}
        for action, files in [("review", self.files), ("ask", self.files[1:])]:
            result = main(action, files, question="trial", client=self.client, index=index)
            self.assertIn("[B.pdf, 2]", result["answer"])
            self.assertEqual("[A.pdf, 2]" in result["answer"], action=="review")

    def test_fake(self):
        """伪造编号、原句或页码均不予展示。"""
        for key, quote, body in [("E9","0123456789","结论"), ("E1","00000000","结论"),
                                 ("E1","0123456789","结论 [A, 99]")]:
            obj = {"claims":[{"text":body, "refs":[{"id":key,"quote":quote}]}]}
            self.assertEqual(verify(obj, {"E1":{"text":"0123456789"}})["answer"], REFUSAL)

    def test_note(self):
        """划选原句和页码在 Markdown 中可回查。"""
        self.client.ask.return_value = {"分类":"方法","批注":"样本量"}
        n = main("note", self.files[:1], client=self.client, page=2, quote="42 adults")["note"]
        self.assertIn("[A.pdf, 2]", main("export", notes=[n])["markdown"])

    @patch.dict(os.environ, {"MODEL_PROVIDER":"deepseek","DEEPSEEK_API_KEY":"test"})
    def test_timeout(self):
        """超时转换为可展示的错误。"""
        client = ModelClient()
        client.api = Mock()
        client.api.chat.completions.create.side_effect = APITimeoutError(request=Mock())
        with self.assertRaisesRegex(AssistantError, "超时"):
            client.ask("test", {})


if __name__ == "__main__":
    unittest.main()
