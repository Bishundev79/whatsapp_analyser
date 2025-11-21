# ai_insights.py

import pandas as pd
import streamlit as st
from transformers import pipeline, AutoModelForSeq2SeqLM, AutoTokenizer

@st.cache_resource
def get_summarizer(model_name="sshleifer/distilbart-cnn-6-6"):
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    summarizer = pipeline("summarization", model=model, tokenizer=tokenizer)
    return summarizer

def text_chunker(text, max_length=1024):
    sentences = text.split('. ')
    chunks, chunk = [], ""
    for s in sentences:
        if len(chunk) + len(s) < max_length:
            chunk += s + ". "
        else:
            chunks.append(chunk.strip())
            chunk = s + ". "
    if chunk:
        chunks.append(chunk.strip())
    return chunks

def generate_chat_summary(df, model_name="sshleifer/distilbart-cnn-6-6", min_length=40, max_length=120):
    messages = df[~df['IsSystem']]['Message'].astype(str).tolist()
    text = " ".join(messages)
    if not text.strip():
        return "No messages found to summarize."
    chunks = text_chunker(text, max_length=1024)
    summarizer = get_summarizer(model_name)
    summaries = []
    for chunk in chunks:
        summary = summarizer(chunk, min_length=min_length, max_length=max_length, do_sample=False, truncation=True)[0]['summary_text']
        summaries.append(summary)
    # return the most concise part (first chunk or join smaller than 4-5 sentences)
    result = " ".join(summaries)
    # (Optional: truncate to 4-5 sentences for brevity)
    if result.count(".") > 5:
        result = '. '.join(result.split('.')[:5]) + '.'
    return result

def render_ai_insights_tab(filtered_df):
    st.header("🤖 AI Chat Summary")
    st.markdown("Generate a short natural language summary for this group conversation.")

    if st.button("Generate Chat Summary (AI)"):
        with st.spinner('Generating summary...'):
            summary = generate_chat_summary(filtered_df)
            st.success("Chat Summary:")
            st.write(summary)
