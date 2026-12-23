"""Streamlit 本地阅读工作台。"""
import streamlit as st
from model_client import AssistantError, ModelClient
from pdf_parser import parse_pdf
from reading import card, make_note, markdown
from rag import Index, answer

st.set_page_config(page_title="文献助手", layout="wide")
state = st.session_state
for key, default in {"papers": {}, "cards": {}, "notes": [], "chats": {}, "drafts": {}}.items():
    state.setdefault(key, default)

reader = st.components.v2.component(
    "paper_reader",
    html='<pre style="white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;line-height:1.9"></pre>',
    js="""export default function(component) {
      const {parentElement, data, setTriggerValue} = component;
      const box = parentElement.querySelector('pre');
      if (box.textContent !== data) box.textContent = data;
      box.onpointerup = () => {
        const selection = parentElement.getSelection?.() || window.getSelection();
        const text = selection?.toString().trim();
        if (text && data.includes(text)) setTriggerValue('quote', text);
      };
    }"""
)


def show_result(result):
    """展示纯文本和可展开核对的原文证据。"""
    st.text(result["answer"])
    if result["sources"]:
        with st.expander("查看原文摘录"):
            for src in result["sources"]:
                st.text(f"{src['name']} · 第 {src['page']} 页\n{src['quote']}")


def run_query(papers, question, review=False, history=()):
    """复用会话向量库，仅在开始提问后下载模型。"""
    client = ModelClient()
    if "index" not in state:
        state.index = Index()
    return answer(client, state.index, papers, question, review, history)


def read_view(papers):
    """按需生成卡片，单篇失败不影响其余文献。"""
    if st.button("生成五段式卡片", type="primary"):
        for p in papers:
            with st.spinner("正在阅读 " + p.name):
                try:
                    state.cards[p.uid] = card(ModelClient(), p)
                except AssistantError as exc:
                    st.error(f"{p.name} · {exc}")
    for i in range(0, len(papers), 2):
        for col, paper in zip(st.columns(min(2, len(papers)-i)), papers[i:i+2]):
            if paper.uid in state.cards:
                with col.container(border=True):
                    st.subheader(paper.name)
                    for field, value in state.cards[paper.uid].items():
                        st.markdown(f"**{field}**")
                        st.text(value)


def notes_view(papers):
    """把原文选择事件转成可编辑笔记，支持手动粘贴兜底。"""
    p = st.selectbox("当前文献", papers, format_func=lambda item: item.name)
    page = st.number_input("PDF 页码", 1, len(p.pages), key="page"+p.uid)
    left, right = st.columns([3, 2])
    key = f"{p.uid}_{page}"
    with left.container(height=500):
        selection = reader(data=p.pages[page-1], key=key, on_quote_change=lambda: None)
    with right:
        if selection.quote:
            state["text"+key] = selection.quote
        quote = st.text_area("划选左侧原文自动生成笔记，也可粘贴本页原句", key="text"+key)
        if st.button("生成笔记") or selection.quote:
            state.notes.append(make_note(ModelClient(), p, page, quote))
        for i, note in reversed(list(enumerate(state.notes))):
            with st.expander(note["分类"] + " " + note["来源"], expanded=i == len(state.notes)-1):
                st.text(note["原文"])
                note["批注"] = st.text_area("批注", note["批注"], key=f"edit{i}")
        if state.notes:
            st.download_button("导出全部笔记", markdown(state.notes), "笔记.md", "text/markdown")


def workspace():
    """上传、选择文献并隔离各文献组合的会话历史。"""
    st.title("文献助手")
    st.caption("页码按 PDF 文件从 1 起算。请核对摘录与结论，关闭会话前请导出笔记。")
    with st.sidebar:
        st.header("文献库")
        uploads = st.file_uploader("添加 PDF", type=["pdf"], accept_multiple_files=True)
        mode = st.selectbox("解析方式", ["auto", "pymupdf", "marker"],
                            help="自动模式优先 PyMuPDF，无文本时调用 Marker。复杂排版可手动选 marker。")
        if st.button("导入文献", disabled=not uploads):
            for file in uploads:
                try:
                    p = parse_pdf(file.getvalue(), file.name, mode)
                    state.papers[p.name] = p
                    blank = [i for i, t in enumerate(p.pages, 1) if not t]
                    if blank:
                        st.warning(f"{p.name} 未提取到文字的页码 {blank}，可尝试 Marker。")
                except AssistantError as exc:
                    st.error(f"{file.name} · {exc}")
        names = st.multiselect("本次使用", list(state.papers), default=list(state.papers))
        st.info("索引在本机生成。速读会发送全文，问答和综述发送问题与检索片段，划选发送摘录至配置的模型服务。")
    papers = [state.papers[n] for n in names]
    if not papers:
        st.info("从侧栏导入并选择一篇或多篇 PDF，开始阅读。")
        return
    scope = tuple((p.name, p.uid) for p in papers)
    view = st.radio("工作区", ["文献速读", "文献问答", "阅读笔记", "综述草稿"],
                    horizontal=True, label_visibility="collapsed")
    if view == "文献速读":
        read_view(papers)
    elif view == "阅读笔记":
        notes_view(papers)
    elif view == "文献问答":
        chat = state.chats.setdefault(scope, [])
        question = st.chat_input("针对所选文献提问")
        if question:
            with st.spinner("检索并核对原文…"):
                result = run_query(papers, question, history=[q for q, _ in chat])
                chat.append((question, result))
        for q, result in chat:
            st.chat_message("user").text(q)
            with st.chat_message("assistant"):
                show_result(result)
    else:
        topic = st.text_input("综述主题")
        if st.button("生成带引用的草稿", disabled=len(papers)<2 or not topic):
            state.drafts[scope, topic] = run_query(papers, topic, True)
        if (scope, topic) in state.drafts:
            result = state.drafts[scope, topic]
            show_result(result)
            if result["sources"]:
                st.download_button("导出草稿", result["answer"], "综述.md", "text/markdown")


try:
    workspace()
except AssistantError as error:
    st.error(str(error))
except Exception:
    st.error("操作异常，请检查依赖版本、输入文件及本机资源。")
