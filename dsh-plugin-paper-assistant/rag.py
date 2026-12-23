"""本地多语言向量检索与可核查的逐论断引用。"""
import re
from uuid import uuid4

import prompts
from model_client import AssistantError

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REFUSAL = "所选文献中未找到足以核验的证据。"


def chunks(paper):
    """页内重叠切块，绝不跨页。"""
    for page, body in enumerate(paper.pages, 1):
        for start in range(0, len(body), 270):
            part = body[start:start+340].strip()
            if part:
                yield f"{paper.uid}:{page}:{start}", page, part
            if start + 340 >= len(body):
                break


class Index:
    """会话独立的 Chroma 集合，按需索引。"""

    def __init__(self, encoder=None):
        """显式提供向量，避免 Chroma 再次下载默认模型。"""
        try:
            import chromadb
            from chromadb.config import Settings
            if encoder is None:
                from fastembed import TextEmbedding
                encoder = TextEmbedding(model_name=MODEL)
            self.encoder = encoder
            self.db = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
            self.col = self.db.create_collection("paper_" + uuid4().hex,
                                                 embedding_function=None,
                                                 metadata={"hnsw:space": "cosine"})
            self.ready = set()
        except Exception as exc:
            raise AssistantError("索引启动失败，请检查 Chroma 及 FastEmbed 模型下载。") from exc

    def add(self, paper):
        """分批写入向量和页码，失败重试时按稳定 ID 覆盖。"""
        if paper.uid in self.ready:
            return
        from itertools import islice
        rows = chunks(paper)
        while batch := list(islice(rows, 64)):
            texts = [r[2] for r in batch]
            self.col.upsert(ids=[r[0] for r in batch], documents=texts,
                            embeddings=[v.tolist() for v in self.encoder.embed(texts)],
                            metadatas=[{"uid": paper.uid, "page": r[1]} for r in batch])
        self.ready.add(paper.uid)

    def search(self, papers, query, k=8):
        """分别过滤每篇文献并分配召回名额，防止高分长文挤掉其他来源。"""
        if not 1 <= len(papers) <= 12 or len({p.name for p in papers}) != len(papers):
            raise AssistantError("请选择 1 至 12 篇名称不同的 PDF。")
        try:
            vector = next(iter(self.encoder.embed([query]))).tolist()
            results = {}
            for paper in papers:
                self.add(paper)
                hits = self.col.query(query_embeddings=[vector], where={"uid": paper.uid},
                                      n_results=max(2, k // len(papers)))
                for body, meta in zip(hits["documents"][0], hits["metadatas"][0]):
                    results[f"E{len(results)+1}"] = {
                        "name": paper.name, "page": meta["page"], "text": body}
            return results
        except Exception as exc:
            raise AssistantError("向量写入或检索失败，请检查模型缓存与可用内存。") from exc


def verify(obj, evidence, required=()):
    """只显示摘录可回查的论断，引用标签完全来自检索元数据。"""
    lines, sources = [], []
    claims = obj.get("claims")
    if not isinstance(claims, list):
        raise AssistantError("模型未按约定返回 claims 数组。")
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        body, refs = claim.get("text"), claim.get("refs")
        if not isinstance(body, str) or not body.strip() or re.search(r"[\[\]【】]", body):
            continue
        if not isinstance(refs, list) or not refs:
            continue
        checked = []
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get("id"), str):
                break
            hit, quote = evidence.get(ref["id"]), ref.get("quote")
            if not hit or not isinstance(quote, str) or len(quote.strip()) < 8 or quote not in hit["text"]:
                break
            checked.append({"name": hit["name"], "page": hit["page"], "quote": quote})
        else:
            labels = dict.fromkeys(f"[{s['name']}, {s['page']}]" for s in checked)
            lines.append(" ".join(body.split()) + " " + " ".join(labels))
            sources.extend(checked)
    if set(required) - {s["name"] for s in sources}:
        return {"answer": "证据未覆盖全部所选文献，无法生成完整综述。", "sources": []}
    return {"answer": "\n\n".join(lines) or REFUSAL, "sources": sources}


def answer(client, index, papers, question, review=False, history=()):
    """在选定范围内检索，综述要求每篇至少有一处可核验来源。"""
    if not question.strip() or len(question) > 1500:
        raise AssistantError("问题或主题长度需为 1 至 1500 字。")
    if review and len(papers) < 2:
        raise AssistantError("综述至少需要两篇文献。")
    recent = [] if review else list(history[-2:])
    evidence = index.search(papers, question + " " + " ".join(recent), 24 if review else 8)
    if not evidence:
        return verify({"claims": []}, {})
    obj = client.ask(prompts.REVIEW if review else prompts.QA,
                     {"question": question, "history": recent, "evidence": evidence})
    return verify(obj, evidence, [p.name for p in papers] if review else [])
