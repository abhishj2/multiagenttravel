
import os
from datetime import datetime

import streamlit as st
from langchain_core.messages import HumanMessage

from main import app


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI Travel Booking System",
    page_icon="✈️",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, .stApp {
    font-family: 'Inter', sans-serif;
    background-color: #080d14;
}

.hero {
    background: linear-gradient(120deg, #0c1a2e, #102b4a);
    border: 1px solid #1e3a5c;
    border-radius: 18px;
    padding: 45px 25px;
    text-align: center;
    margin-bottom: 25px;
}

.hero h1 {
    color: #ffffff;
    font-size: 2.5rem;
    font-weight: 700;
}

.hero p {
    color: #94adc8;
    font-size: 1rem;
}

.stButton > button {
    background: linear-gradient(135deg, #1a6bbf, #0a3d75);
    color: white !important;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 10px;
}

.stButton > button:hover {
    background: #2278d4;
    color: white !important;
}

.stTextArea textarea,
.stTextInput input {
    background: #0e1a2b !important;
    color: white !important;
    border: 1px solid #1e3050 !important;
    border-radius: 10px !important;
}

[data-testid="stSidebar"] {
    background: #090e18;
}

[data-testid="stStatusWidget"] {
    background: #0e1a2e !important;
    border: 1px solid #1e3050 !important;
    border-radius: 12px !important;
}

[data-testid="stMetric"] {
    background: #0e1623;
    border: 1px solid #1e2e44;
    padding: 15px;
    border-radius: 12px;
}

h1, h2, h3, p, li, label {
    color: #e0edf8;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

AGENT_META = {
    "flight_agent": ("✈️", "Flight Agent"),
    "hotel_agent": ("🏨", "Hotel Agent"),
    "itinerary_agent": ("🗓️", "Itinerary Agent"),
    "final_agent": ("🧠", "Final Agent")
}

QUICK_PROMPTS = [
    "7-day Japan trip under ₹2L",
    "Paris trip for 5 days",
    "Dubai weekend trip",
    "Bali backpacking for 10 days"
]

DESTINATIONS = [
    ("🇯🇵 Tokyo", "https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?w=300&q=70"),
    ("🇫🇷 Paris", "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=300&q=70"),
    ("🇹🇭 Bangkok", "https://images.unsplash.com/photo-1508009603885-50cf7c579365?w=300&q=70"),
    ("🇮🇹 Rome", "https://images.unsplash.com/photo-1552832230-c0197dd311b5?w=300&q=70"),
    ("🇦🇪 Dubai", "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=300&q=70")
]


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("## 🌍 AI Travel Planner")

    st.divider()

    thread_id = st.text_input(
        "👤 User ID",
        value="user_abhisake",
        help="Unique ID used for LangGraph conversation persistence."
    )

    st.divider()

    st.markdown("### ⚙️ Powered By")

    technologies = [
        "🔗 LangGraph",
        "🧠 Groq · GPT OSS 120B",
        "🐘 PostgreSQL",
        "🔍 Tavily Search",
        "✈️ AviationStack",
        "🎈 Streamlit"
    ]

    for technology in technologies:
        st.markdown(f"- {technology}")

    st.divider()

    st.markdown("### 🤖 Agent Pipeline")

    for icon, name in AGENT_META.values():
        st.markdown(f"{icon} {name}")


# --------------------------------------------------
# HERO SECTION
# --------------------------------------------------

st.markdown("""
<div class="hero">
<div style="color:#7ab8f5; font-weight:600;">
✦ MULTI-AGENT AI SYSTEM
</div>
<h1>✈️ AI Travel Booking System</h1>
<p>
Your intelligent travel assistant.<br>
Search flights, discover hotels and generate
personalized travel itineraries.
</p>
</div>
""", unsafe_allow_html=True)



# --------------------------------------------------
# DESTINATION IMAGES
# --------------------------------------------------

st.markdown("### 🌍 Explore Destinations")

columns = st.columns(5)

for column, (name, image_url) in zip(columns, DESTINATIONS):

    with column:

        st.image(
            image_url,
            caption=name,
            use_container_width=True
        )


# --------------------------------------------------
# TRAVEL INPUT
# --------------------------------------------------

st.divider()

st.markdown("### 🗺️ Describe Your Trip")

# Quick prompt buttons

quick_columns = st.columns(4)

for column, prompt in zip(quick_columns, QUICK_PROMPTS):

    with column:

        if st.button(prompt, key=f"quick_{prompt}"):

            st.session_state["user_query"] = prompt


user_query = st.text_area(
    "Travel Query",
    placeholder=(
        "Example: Plan a complete 7-day trip to Japan "
        "from Kolkata including flights, hotels and sightseeing "
        "under ₹2 lakhs."
    ),
    height=110,
    key="user_query",
    label_visibility="collapsed"
)


# --------------------------------------------------
# GENERATE BUTTON
# --------------------------------------------------

generate = st.button(
    "🚀 Generate My Travel Plan",
    use_container_width=True
)


# --------------------------------------------------
# EXECUTE LANGGRAPH
# --------------------------------------------------

if generate:

    if not user_query.strip():

        st.warning("Please describe your travel requirements.")

    elif not thread_id.strip():

        st.warning("Please enter a valid User ID.")

    else:

        config = {
            "configurable": {
                "thread_id": thread_id.strip()
            }
        }

        collected = {
            "flight_results": "",
            "hotel_results": "",
            "itinerary": "",
            "final_response": "",
            "agents_completed": [],
            "agent_runs": 0
        }

        st.divider()

        st.markdown("## 🤖 Live Agent Execution")

        try:

            progress = st.progress(
                0,
                text="Initializing travel agents..."
            )

            for chunk in app.stream(

                {
                    "messages": [
                        HumanMessage(content=user_query)
                    ],

                    "user_query": user_query,

                    "flight_results": "",

                    "hotel_results": "",

                    "itinerary": "",

                    "llm_calls": 0
                },

                config=config,

                stream_mode="updates"

            ):

                for node_name, state_update in chunk.items():

                    icon, label = AGENT_META.get(
                        node_name,
                        ("⚙️", node_name)
                    )

                    collected["agent_runs"] += 1

                    collected["agents_completed"].append(
                        node_name
                    )

                    progress.progress(
                        len(collected["agents_completed"]) / 4,
                        text=f"{icon} Running {label}..."
                    )

                    with st.status(
                        f"{icon} {label}",
                        state="running",
                        expanded=True
                    ) as status:

                        # --------------------------
                        # FLIGHT AGENT
                        # --------------------------

                        if node_name == "flight_agent":

                            collected["flight_results"] = (
                                state_update.get(
                                    "flight_results", ""
                                )
                            )

                            st.markdown(
                                collected["flight_results"]
                                or "_No flight information returned._"
                            )

                        # --------------------------
                        # HOTEL AGENT
                        # --------------------------

                        elif node_name == "hotel_agent":

                            collected["hotel_results"] = (
                                state_update.get(
                                    "hotel_results", ""
                                )
                            )

                            st.markdown(
                                collected["hotel_results"]
                                or "_No hotel information returned._"
                            )

                        # --------------------------
                        # ITINERARY AGENT
                        # --------------------------

                        elif node_name == "itinerary_agent":

                            collected["itinerary"] = (
                                state_update.get(
                                    "itinerary", ""
                                )
                            )

                            st.markdown(
                                collected["itinerary"]
                                or "_No itinerary generated._"
                            )

                        # --------------------------
                        # FINAL AGENT
                        # --------------------------

                        elif node_name == "final_agent":

                            messages = state_update.get(
                                "messages", []
                            )

                            if messages:

                                collected["final_response"] = (
                                    messages[-1].content
                                )

                            st.markdown(
                                collected["final_response"]
                                or "_No final travel plan generated._"
                            )

                        status.update(
                            label=f"✅ {label} completed",
                            state="complete",
                            expanded=False
                        )

            progress.progress(
                100,
                text="Travel planning completed!"
            )

            st.success("Your travel plan has been generated successfully!")

            # --------------------------------------------------
            # METRICS
            # --------------------------------------------------

            st.divider()

            st.markdown("## 📊 Execution Summary")

            agents_completed = len(
                collected["agents_completed"]
            )

            # Only itinerary_agent and final_agent invoke Groq.
            llm_calls = sum(
                1
                for agent in collected["agents_completed"]
                if agent in ("itinerary_agent", "final_agent")
            )

            external_calls = sum(
                1
                for agent in collected["agents_completed"]
                if agent in ("flight_agent", "hotel_agent")
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Agents Completed",
                f"{agents_completed}/4"
            )

            col2.metric(
                "Groq LLM Calls",
                llm_calls
            )

            col3.metric(
                "External Data Agents",
                external_calls
            )

            # --------------------------------------------------
            # FINAL TRAVEL PLAN
            # --------------------------------------------------

            st.divider()

            st.markdown("## 🧠 Your Final Travel Plan")

            if collected["final_response"]:

                with st.container(border=True):

                    st.markdown(
                        collected["final_response"]
                    )

            else:

                st.warning(
                    "The workflow completed without a final response."
                )

            # --------------------------------------------------
            # SAVE REPORT
            # --------------------------------------------------

            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )

            filename = f"travel_plan_{timestamp}.md"

            save_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "travel_plans"
            )

            os.makedirs(
                save_dir,
                exist_ok=True
            )

            file_content = f"""# Your Personal Travel Plan

**User ID:** {thread_id}

**Travel Request:** {user_query}

**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

---

## ✈️ Flight Information

{collected['flight_results'] or 'No flight information available.'}

---

## 🏨 Hotel Information

{collected['hotel_results'] or 'No hotel information available.'}

---

## 🗓️ Detailed Itinerary

{collected['itinerary'] or 'No itinerary available.'}

---

## 🧠 Final Travel Plan

{collected['final_response'] or 'No final response available.'}

---

## Execution Summary

- Agents completed: {agents_completed}/4
- Groq LLM calls: {llm_calls}
- External data agents: {external_calls}

"""

            file_path = os.path.join(
                save_dir,
                filename
            )

            with open(
                file_path,
                "w",
                encoding="utf-8"
            ) as file:

                file.write(file_content)

            st.divider()

            st.markdown("## 💾 Save Your Travel Plan")

            download_col, save_col = st.columns([1, 2])

            with download_col:

                st.download_button(
                    label="⬇️ Download Travel Plan",
                    data=file_content,
                    file_name=filename,
                    mime="text/markdown",
                    use_container_width=True
                )

            with save_col:

                st.info(
                    f"Automatically saved: travel_plans/{filename}"
                )

        except Exception as error:

            st.error(
                f"Travel planning failed: {error}"
            )

            st.exception(error)
