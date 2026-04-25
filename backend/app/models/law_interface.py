import pickle
import json
import numpy as np
import scipy.sparse as sp
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from transformers import T5ForConditionalGeneration, T5Tokenizer
import torch
import gradio as gr

# ── Load saved models ────────────────────────────────────────────────────────
print("Loading models...")

with open("tfidf_vectorizer.pkl", "rb") as f:
    tfidf = pickle.load(f)

with open("articles.pkl", "rb") as f:
    articles = pickle.load(f)

tfidf_matrix = sp.load_npz("tfidf_matrix.npz")

MODEL_NAME = "google/flan-t5-base"
tokenizer  = T5Tokenizer.from_pretrained(MODEL_NAME)
model      = T5ForConditionalGeneration.from_pretrained(MODEL_NAME)
device     = "cuda" if torch.cuda.is_available() else "cpu"
model      = model.to(device)

print(f"✅ All models loaded on {device}")

# ── Core functions ────────────────────────────────────────────────────────────
def retrieve_top_k(question, k=3):
    q_vec  = tfidf.transform([question])
    scores = cosine_similarity(q_vec, tfidf_matrix).flatten()
    top_k  = scores.argsort()[::-1][:k]
    return top_k, scores[top_k]

def generate_answer(question, context):
    prompt = (
        "You are a helpful legal assistant. "
        "Answer the following question in simple, clear English based on the law context provided.\n\n"
        f"Law Context: {context}\n\n"
        f"Question: {question}\n\n"
        "Simple Answer:"
    )
    inputs  = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True).to(device)
    outputs = model.generate(**inputs, max_new_tokens=200, num_beams=4, early_stopping=True)
    return tokenizer.decode(outputs[0], skip_special_tokens=True)

def ask_law(question):
    if not question.strip():
        return "", "", []

    top_idx, scores = retrieve_top_k(question, k=3)

    context_parts = []
    sources_html  = ""
    for rank, (i, score) in enumerate(zip(top_idx, scores)):
        art = articles[i]
        context_parts.append(
            f"Article {art['article_number']} - {art['title']}: {art['description']}"
        )
        sources_html += f"""
        <div style='background:#f0f4ff;border-left:4px solid #4f46e5;
                    padding:12px;margin:8px 0;border-radius:6px;'>
            <b style='color:#4f46e5'>#{rank+1} — Article {art['article_number']}: {art['title']}</b>
            <span style='float:right;background:#4f46e5;color:white;
                         padding:2px 8px;border-radius:12px;font-size:12px;'>
                {score*100:.1f}% match
            </span>
            <p style='margin:6px 0 0 0;color:#374151;font-size:14px;'>{art['description'][:200]}...</p>
        </div>"""

    answer = generate_answer(question, " | ".join(context_parts))
    return answer, sources_html

# ── Chat history handler ──────────────────────────────────────────────────────
def chat(question, history):
    if not question.strip():
        return history, "", ""
    answer, sources = ask_law(question)
    history.append((question, answer))
    return history, sources, ""

# ── Gradio Interface ──────────────────────────────────────────────────────────
css = """
#header {
    text-align: center;
    background: linear-gradient(135deg, #1e3a5f 0%, #4f46e5 100%);
    padding: 30px;
    border-radius: 12px;
    margin-bottom: 20px;
    color: white;
}
#header h1 { font-size: 2rem; margin: 0; }
#header p  { margin: 8px 0 0 0; opacity: 0.85; font-size: 1rem; }
.chat-bubble { font-size: 15px; }
footer { display: none !important; }
"""

with gr.Blocks(css=css, title="Law Q&A Assistant") as demo:

    # Header
    gr.HTML("""
    <div id='header'>
        <h1>⚖️ Law Q&A Assistant</h1>
        <p>Ask any question about the law and get a simple, clear answer in plain English.</p>
    </div>
    """)

    with gr.Row():
        # Left — Chat
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(
                label="Conversation",
                height=420,
                elem_classes=["chat-bubble"],
                bubble_full_width=False
            )
            with gr.Row():
                question_box = gr.Textbox(
                    placeholder="e.g. What is domicile? / What happens when someone disappears?",
                    label="Your Question",
                    lines=2,
                    scale=5
                )
                send_btn = gr.Button("Ask ➤", variant="primary", scale=1)

            clear_btn = gr.Button("🗑️ Clear Chat", variant="secondary")

        # Right — Sources
        with gr.Column(scale=2):
            gr.Markdown("### 📚 Relevant Law Articles")
            sources_box = gr.HTML(
                value="<p style='color:#9ca3af;padding:20px;'>Sources will appear here after you ask a question.</p>"
            )

    # Example questions
    gr.Markdown("### 💡 Try these questions:")
    with gr.Row():
        ex1 = gr.Button("What is domicile?")
        ex2 = gr.Button("How is a person declared dead?")
        ex3 = gr.Button("What rights does a child have?")
        ex4 = gr.Button("Can a spouse change their name?")
        ex5 = gr.Button("What is parental authority?")

    # Stats row
    with gr.Row():
        gr.HTML(f"""
        <div style='display:flex;gap:16px;margin-top:10px;'>
            <div style='background:#f0fdf4;border:1px solid #86efac;padding:12px 20px;
                        border-radius:8px;text-align:center;flex:1;'>
                <div style='font-size:1.5rem;font-weight:bold;color:#16a34a;'>{len(articles)}</div>
                <div style='color:#374151;font-size:13px;'>Law Articles</div>
            </div>
            <div style='background:#eff6ff;border:1px solid #93c5fd;padding:12px 20px;
                        border-radius:8px;text-align:center;flex:1;'>
                <div style='font-size:1.5rem;font-weight:bold;color:#2563eb;'>85.71%</div>
                <div style='color:#374151;font-size:13px;'>Top-1 Accuracy</div>
            </div>
            <div style='background:#faf5ff;border:1px solid #c4b5fd;padding:12px 20px;
                        border-radius:8px;text-align:center;flex:1;'>
                <div style='font-size:1.5rem;font-weight:bold;color:#7c3aed;'>94.93%</div>
                <div style='color:#374151;font-size:13px;'>Top-3 Accuracy</div>
            </div>
            <div style='background:#fff7ed;border:1px solid #fdba74;padding:12px 20px;
                        border-radius:8px;text-align:center;flex:1;'>
                <div style='font-size:1.5rem;font-weight:bold;color:#ea580c;'>TF-IDF</div>
                <div style='color:#374151;font-size:13px;'>+ Flan-T5</div>
            </div>
        </div>
        """)

    # State
    history_state = gr.State([])

    # Events
    def handle_send(question, history):
        return chat(question, history)

    send_btn.click(
        fn=handle_send,
        inputs=[question_box, history_state],
        outputs=[chatbot, sources_box, question_box]
    ).then(lambda h: h, inputs=[chatbot], outputs=[history_state])

    question_box.submit(
        fn=handle_send,
        inputs=[question_box, history_state],
        outputs=[chatbot, sources_box, question_box]
    ).then(lambda h: h, inputs=[chatbot], outputs=[history_state])

    def load_example(q, history):
        return chat(q, history)

    for btn, q in [
        (ex1, "What is domicile?"),
        (ex2, "How is a person declared dead if they disappear?"),
        (ex3, "What rights does a child have regarding their name?"),
        (ex4, "Can a spouse change their name after marriage?"),
        (ex5, "What is parental authority?"),
    ]:
        btn.click(
            fn=lambda h, question=q: load_example(question, h),
            inputs=[history_state],
            outputs=[chatbot, sources_box, question_box]
        ).then(lambda h: h, inputs=[chatbot], outputs=[history_state])

    clear_btn.click(
        fn=lambda: ([], "<p style='color:#9ca3af;padding:20px;'>Sources will appear here after you ask a question.</p>", []),
        outputs=[chatbot, sources_box, history_state]
    )

if __name__ == "__main__":
    demo.launch(share=False, inbrowser=True)
