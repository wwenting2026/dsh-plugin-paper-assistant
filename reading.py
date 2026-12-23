"""分段阅读与笔记。"""
import json
from model_client import AssistantError
import prompts


def batches(items, limit=16000):
    """按序打包已切分的材料，保留末尾不足一批的部分。"""
    batch, size = [], 0
    for item in items:
        length = len(json.dumps(item, ensure_ascii=False))
        if batch and size + length > limit:
            yield batch
            batch, size = [], 0
        batch.append(item)
        size += length
    if batch:
        yield batch


def card(client, paper):
    """逐批提取长文，递归合并直到只剩一张有效卡片。"""
    def extract(prompt, group):
        """只接受五个非空文本字段，限制异常响应长度。"""
        obj = client.ask(prompt, group)
        if any(not isinstance(obj.get(k), str) or not obj[k].strip()
               or len(obj[k]) > 600 for k in prompts.FIELDS):
            raise AssistantError("速读卡片字段缺失或过长，请重试。")
        return {k: obj[k].strip() for k in prompts.FIELDS}

    pieces = ({"page": i, "text": page[j:j+7000]}
              for i, page in enumerate(paper.pages, 1)
              for j in range(0, len(page), 7000))
    cards = [extract(prompts.CARD, b) for b in batches(pieces)]
    while len(cards) > 1:
        cards = [extract(prompts.MERGE, cards[i:i+4]) for i in range(0, len(cards), 4)]
    return cards[0]


def make_note(client, paper, page, quote):
    """验证划选文本属于当前页，生成分类和批注。"""
    if not (1 <= page <= len(paper.pages) and quote.strip()
            and len(quote) <= 4000 and quote in paper.pages[page-1]):
        raise AssistantError("请在当前页选择 1 至 4000 字的连续原文。")
    obj = client.ask(prompts.NOTE, {"quote": quote})
    if obj.get("分类") not in (*prompts.FIELDS, "其他") or not isinstance(
            obj.get("批注"), str) or not obj["批注"].strip():
        raise AssistantError("笔记格式无效，请重试。")
    return {"分类": obj["分类"], "批注": obj["批注"], "原文": quote,
            "来源": f"[{paper.name}, {page}]"}


def markdown(notes):
    """导出包含引用、摘录和批注的 Markdown。"""
    return "\n\n".join(f"## {n['分类']} {n['来源']}\n\n> " +
                       n["原文"].replace("\n", "\n> ") + "\n\n" + n["批注"]
                       for n in notes)
