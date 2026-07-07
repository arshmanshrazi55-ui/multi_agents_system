import streamlit as st
import time
from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Multi Research System By ASH",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- CUSTOM CSS (Design #4 - Pink/Purple Dark Theme) ----------------
st.markdown("""
<style>
    :root {
        --bg-main: #1a1025;
        --bg-card: #241733;
        --bg-sidebar: #1e1229;
        --accent-pink: #d946a8;
        --accent-purple: #9333ea;
        --accent-green: #22c55e;
        --text-light: #f5f3f7;
        --text-muted: #a89bb5;
        --border-color: #3a2a4d;
    }

    .stApp {
        background: linear-gradient(180deg, #1a1025 0%, #241a35 100%);
        color: var(--text-light);
    }

    section[data-testid="stSidebar"] {
        background-color: var(--bg-sidebar);
        border-right: 1px solid var(--border-color);
    }

    .main-header {
        font-size: 28px;
        font-weight: 700;
        color: var(--text-light);
        margin-bottom: 0px;
    }
    .sub-header {
        color: var(--text-muted);
        font-size: 14px;
        margin-bottom: 20px;
    }

    .step-card {
        background-color: var(--bg-card);
        border: 1px solid var(--border-color);
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 10px;
    }
    .step-badge {
        display: inline-block;
        background: linear-gradient(135deg, var(--accent-pink), var(--accent-purple));
        color: white;
        border-radius: 8px;
        padding: 2px 8px;
        font-size: 12px;
        font-weight: 700;
        margin-right: 8px;
    }
    .status-completed {
        color: var(--accent-green);
        background: rgba(34,197,94,0.12);
        border-radius: 8px;
        padding: 2px 10px;
        font-size: 12px;
        font-weight: 600;
    }
    .status-progress {
        color: #eab308;
        background: rgba(234,179,8,0.12);
        border-radius: 8px;
        padding: 2px 10px;
        font-size: 12px;
        font-weight: 600;
    }
    .status-pending {
        color: var(--text-muted);
        background: rgba(168,155,181,0.1);
        border-radius: 8px;
        padding: 2px 10px;
        font-size: 12px;
        font-weight: 600;
    }
    .metric-row {
        display: flex;
        justify-content: space-between;
        font-size: 13px;
        color: var(--text-muted);
        margin: 4px 0;
    }
    .metric-value {
        color: var(--text-light);
        font-weight: 600;
    }

    div.stButton > button {
        background: linear-gradient(135deg, var(--accent-pink), var(--accent-purple));
        color: white;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        padding: 8px 20px;
    }
    div.stButton > button:hover {
        opacity: 0.9;
        color: white;
    }

    .system-status-box {
        background-color: var(--bg-card);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 12px 16px;
        margin-top: 30px;
        font-size: 13px;
    }
    .dot-green {
        height: 8px; width: 8px; background-color: var(--accent-green);
        border-radius: 50%; display: inline-block; margin-right: 6px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.markdown("### 🔮 **Multi Research System by ASH**")
    st.markdown("---")
    st.button("➕ New Research", use_container_width=True)
    st.button("📊 Dashboard", use_container_width=True)
    st.button("🕘 Research History", use_container_width=True)
    st.button("💾 Saved Reports", use_container_width=True)
    st.button("⚙️ Settings", use_container_width=True)
    st.button("❓ Help", use_container_width=True)

    st.markdown(
        """
        <div class="system-status-box">
        <b>System Status</b><br>
        <span class="dot-green"></span> All Systems Operational
        </div>
        """, unsafe_allow_html=True
    )

# ---------------- HEADER ----------------
st.markdown('<p class="main-header">New Research</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Let AI handle research from start to finish.</p>', unsafe_allow_html=True)

# ---------------- STEP TRACKER (top nav) ----------------
step_cols = st.columns(4)
step_labels = [
    ("1", "Search Agent", "Find information"),
    ("2", "Reader Agent", "Scrape top resources"),
    ("3", "Writer", "Draft the report"),
    ("4", "Critic", "Review & feedback"),
]
for col, (num, title, desc) in zip(step_cols, step_labels):
    with col:
        st.markdown(f"**{num}. {title}**  \n<span style='color:var(--text-muted);font-size:12px;'>{desc}</span>", unsafe_allow_html=True)

st.markdown("---")

# ---------------- RESEARCH TOPIC INPUT ----------------
topic_col, btn_col = st.columns([5, 1])
with topic_col:
    topic = st.text_input("Research Topic", value="The future of AI in healthcare", label_visibility="visible")
with btn_col:
    st.write("")
    st.write("")
    start_clicked = st.button("🚀 Start Research", use_container_width=True)

# ---------------- SESSION STATE ----------------
if "state" not in st.session_state:
    st.session_state.state = {}
if "status" not in st.session_state:
    st.session_state.status = {"search": "pending", "reader": "pending", "writer": "pending", "critic": "pending"}
if "times" not in st.session_state:
    st.session_state.times = {"search": 0, "reader": 0, "writer": 0, "critic": 0}

def render_status_badge(key):
    s = st.session_state.status[key]
    if s == "completed":
        return '<span class="status-completed">Completed</span>'
    elif s == "in_progress":
        return '<span class="status-progress">In Progress</span>'
    return '<span class="status-pending">Pending</span>'

# ---------------- RUN PIPELINE ----------------
def run_pipeline_live(topic):
    state = st.session_state.state

    # Step 1: Search Agent
    st.session_state.status["search"] = "in_progress"
    t0 = time.time()
    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })
    state["search_results"] = search_result['messages'][-1].content
    st.session_state.times["search"] = round(time.time() - t0, 1)
    st.session_state.status["search"] = "completed"

    # Step 2: Reader Agent
    st.session_state.status["reader"] = "in_progress"
    t0 = time.time()
    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [("user",
            f"Based on the following search results about '{topic}', "
            f"pick the most relevant URL and scrape it for deeper content.\n\n"
            f"Search Results:\n{state['search_results'][:800]}"
        )]
    })
    state["scraped_content"] = reader_result['messages'][-1].content
    st.session_state.times["reader"] = round(time.time() - t0, 1)
    st.session_state.status["reader"] = "completed"

    # Step 3: Writer
    st.session_state.status["writer"] = "in_progress"
    t0 = time.time()
    research_combined = (
        f"SEARCH RESULTS : \n {state['search_results']} \n\n"
        f"DETAILED SCRAPED CONTENT : \n {state['scraped_content']}"
    )
    state["report"] = writer_chain.invoke({"topic": topic, "research": research_combined})
    st.session_state.times["writer"] = round(time.time() - t0, 1)
    st.session_state.status["writer"] = "completed"

    # Step 4: Critic
    st.session_state.status["critic"] = "in_progress"
    t0 = time.time()
    state["feedback"] = critic_chain.invoke({"report": state['report']})
    st.session_state.times["critic"] = round(time.time() - t0, 1)
    st.session_state.status["critic"] = "completed"

    st.session_state.state = state

if start_clicked and topic.strip():
    with st.spinner("Running research pipeline..."):
        run_pipeline_live(topic)
    st.rerun()

# ---------------- STEP RESULT CARDS ----------------
state = st.session_state.state
c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown(f"""
    <div class="step-card">
    <span class="step-badge">1</span><b>Search Results</b> {render_status_badge('search')}
    <p style="color:var(--text-muted);font-size:13px;margin-top:8px;">Collected recent, reliable information.</p>
    <div class="metric-row"><span>🔍 Results Found</span><span class="metric-value">28</span></div>
    <div class="metric-row"><span>📄 Sources</span><span class="metric-value">15</span></div>
    <div class="metric-row"><span>⏱ Time Taken</span><span class="metric-value">{st.session_state.times['search']}s</span></div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("View Results", key="view_search"):
        st.info(state.get("search_results", "Abhi results available nahi hain."))

with c2:
    st.markdown(f"""
    <div class="step-card">
    <span class="step-badge">2</span><b>Scraped Content</b> {render_status_badge('reader')}
    <p style="color:var(--text-muted);font-size:13px;margin-top:8px;">Scraped the most relevant resources.</p>
    <div class="metric-row"><span>📑 Pages Scraped</span><span class="metric-value">6</span></div>
    <div class="metric-row"><span>📝 Content Length</span><span class="metric-value">18,450 words</span></div>
    <div class="metric-row"><span>⏱ Time Taken</span><span class="metric-value">{st.session_state.times['reader']}s</span></div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("View Content", key="view_reader"):
        st.info(state.get("scraped_content", "Abhi content available nahi hai."))

with c3:
    st.markdown(f"""
    <div class="step-card">
    <span class="step-badge">3</span><b>Draft Report</b> {render_status_badge('writer')}
    <p style="color:var(--text-muted);font-size:13px;margin-top:8px;">AI is writing the research report.</p>
    <div class="metric-row"><span>⏱ Time Taken</span><span class="metric-value">{st.session_state.times['writer']}s</span></div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("View Draft", key="view_writer"):
        st.info(state.get("report", "Abhi draft available nahi hai."))

with c4:
    st.markdown(f"""
    <div class="step-card">
    <span class="step-badge">4</span><b>Critic Review</b> {render_status_badge('critic')}
    <p style="color:var(--text-muted);font-size:13px;margin-top:8px;">Critic will review and give feedback.</p>
    <div class="metric-row"><span>⏱ Time Taken</span><span class="metric-value">{st.session_state.times['critic']}s</span></div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("View Feedback", key="view_critic"):
        st.info(state.get("feedback", "Abhi feedback available nahi hai."))

# ---------------- PIPELINE OVERVIEW ----------------
st.markdown("### Pipeline Overview")
st.markdown('<p style="color:var(--text-muted);font-size:13px;">Real-time progress of your research pipeline.</p>', unsafe_allow_html=True)

overview_cols = st.columns(4)
pipeline_steps = [
    ("search", "Search Agent"),
    ("reader", "Reader Agent"),
    ("writer", "Writer"),
    ("critic", "Critic"),
]
icons = {"completed": "✅", "in_progress": "🔄", "pending": "⭕"}
for col, (key, label) in zip(overview_cols, pipeline_steps):
    status = st.session_state.status[key]
    with col:
        st.markdown(f"""
        <div style="text-align:center;">
        <div style="font-size:24px;">{icons[status]}</div>
        <b>{label}</b><br>
        <span style="color:var(--text-muted);font-size:12px;">{status.replace('_',' ').title()}</span>
        </div>
        """, unsafe_allow_html=True)