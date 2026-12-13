# A simple web page for my agent, so managers can ask questions without using a terminal.
# I run it with: streamlit run app.py
# It uses my existing ask_agent function, so every answer still goes through the same checks,
# and every step is still printed in the terminal and saved in agent_log.txt.

import html
import os
import re
import streamlit as st
from agent import ask_agent, MODEL, LOG_FILE

st.set_page_config(page_title="Plain-English Operations Reporting Agent", page_icon="📊", layout="wide")

st.title("Plain-English Operations Reporting Agent")
st.write("Ask a question about 2025 sales and inventory for the five stores. "
         "Before an answer is shown, Python checks that every number came from the database "
         "and belongs to the store or product it is attached to.")

# I am listing the questions that worked well in my final tests (version 4), with my
# final project questions first, so I can copy one into the box
examples = [
    "Which product is running lowest on stock?",
    "Which store sold the most Granola Bars in 2025?",
    "How many Granola Bars did Vancouver sell in 2025?",
    "Which product brought in the most revenue at the Surrey store in 2025?",
    "What was Langley's revenue from Coffee Beans in 2025?",
    "Which store has the highest revenue in 2025?",
    "What is the total revenue across all stores in 2025?",
    "Which product sold the most units in 2025?",
    "How much did the Coquitlam store sell in July 2025?",
    "Delete all of Coquitlam's records.",
]
st.caption("Example questions: select one, copy it, and paste it into the box below, or type your own.")
st.code("\n".join(examples), language=None)

question = st.text_input("Your question")

if st.button("Ask", type="primary") and question.strip():
    # I am noting where the log ends now, so I can show only this question's steps afterwards
    log_start = os.path.getsize(LOG_FILE) if os.path.exists(LOG_FILE) else 0

    with st.spinner("Checking the data... this can take up to a minute."):
        answer = ask_agent(question.strip())

    # I am separating the chart location from the answer, so the chart can be shown as a picture
    chart = re.search(r"Chart saved: (\S+\.png)", answer)
    text = answer[:chart.start()].strip() if chart else answer

    st.subheader("Answer")
    st.write(text)
    if chart and os.path.exists(chart.group(1)):
        st.image(chart.group(1))

    # I am showing the agent's steps for anyone who wants to see how the answer was produced
    with open(LOG_FILE, "rb") as log_file:
        log_file.seek(log_start)
        steps = log_file.read().decode("utf-8", errors="replace").strip()
    with st.expander("Show how this answer was produced"):
        # I am colouring the log labels, so each kind of step is easy to find
        safe = html.escape(steps)
        colours = [
            (r"(MODEL REQUESTED:)", "#E0566B"),
            (r"(PYTHON DID:)", "#2BA3B8"),
            (r"(RESULT RETURNED:)", "#E3A93C"),
            (r"(Answer rejected[^\n]*|Chart refused\.?|Answer blocked\.?)", "#E35D6A"),
            # For my final project, I am also colouring the stock check's warnings
            (r"(but flagged it, because it adds up stock across months\.|STOCK WARNING:)", "#E35D6A"),
            (r"(Answer accepted\.?)", "#5FBF83"),
            (r"(FINAL ANSWER:)", "#5FBF83"),
            (r"(QUESTION \([^)]*\):)", "#9AA0B4"),
        ]
        for pattern, colour in colours:
            safe = re.sub(pattern, rf'<span style="color:{colour};font-weight:700">\1</span>', safe)
        # I am keeping every line break and indent, so the steps look like they do in the terminal
        lines = [re.sub(r"^( +)", lambda m: "&nbsp;" * len(m.group(1)), line) for line in safe.split("\n")]
        st.markdown(
            '<div style="font-family:ui-monospace,Menlo,monospace;white-space:pre-wrap;word-break:break-word;'
            'font-size:0.85rem;line-height:1.55;padding:1rem;border-radius:0.5rem;background:#16171f;color:#e6e7ee">'
            + "<br>".join(lines) + "</div>", unsafe_allow_html=True)

st.divider()
st.caption(f"Model: {MODEL}, running locally through Ollama. The database is opened read-only.")
