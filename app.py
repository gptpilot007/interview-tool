import streamlit as st
from openai import OpenAI
from config import OLLAMA_BASE_URL

# --------------------------------------------------
# Page Config
# --------------------------------------------------

st.set_page_config(
    page_title="365 Interview Bot",
    page_icon="🤖"
)

st.title("365 Interview Bot")

# --------------------------------------------------
# Session State Initialization
# --------------------------------------------------

defaults = {
    "setup_complete": False,
    "user_message_count": 0,
    "feedback_shown": False,
    "chat_complete": False,
    "messages": [],
    "name": "",
    "experience": "",
    "skills": "",
    "level": "Junior",
    "position": "Data Scientist",
    "company": "Google"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# --------------------------------------------------
# Helper Functions
# --------------------------------------------------

def complete_setup():
    st.session_state.setup_complete = True


def show_feedback():
    st.session_state.feedback_shown = True


def restart_interview():

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()


# --------------------------------------------------
# Setup Screen
# --------------------------------------------------

if not st.session_state.setup_complete:

    st.subheader("Personal Information", divider="rainbow")

    st.session_state.name = st.text_input(
        "Name",
        value=st.session_state.name,
        placeholder="Enter your name"
    )

    st.session_state.experience = st.text_area(
        "Experience",
        value=st.session_state.experience,
        placeholder="Describe your experience"
    )

    st.session_state.skills = st.text_area(
        "Skills",
        value=st.session_state.skills,
        placeholder="List your skills"
    )

    st.subheader("Company and Position", divider="rainbow")

    col1, col2 = st.columns(2)

    with col1:
        st.session_state.level = st.radio(
            "Choose level",
            ["Junior", "Mid Level", "Senior"]
        )

    with col2:
        st.session_state.position = st.selectbox(
            "Choose position",
            [
                "Data Scientist",
                "Data Analyst",
                "Machine Learning Engineer",
                "AI Researcher",
                "Genesys Engineer",
                "Other"
            ]
        )

    st.session_state.company = st.selectbox(
        "Choose company",
        [
            "Google",
            "Microsoft",
            "Amazon",
            "Meta",
            "Apple",
            "Genesys",
            "Other"
        ]
    )

    st.write(
        f"**Selected:** {st.session_state.level} "
        f"{st.session_state.position} "
        f"at {st.session_state.company}"
    )

    st.button(
        "Start Interview",
        on_click=complete_setup
    )

# --------------------------------------------------
# Interview Section
# --------------------------------------------------

if (
    st.session_state.setup_complete
    and not st.session_state.chat_complete
    and not st.session_state.feedback_shown
):

    st.info(
        "Start by introducing yourself.",
        icon="💡"
    )

    client = OpenAI(
        base_url=f"{OLLAMA_BASE_URL}/v1",
        api_key="ollama"
    )

    if "ollama_model" not in st.session_state:
        st.session_state.ollama_model = "llama3"

    # Initial System Prompt
    if not st.session_state.messages:

        st.session_state.messages = [
            {
                "role": "system",
                "content":
                f"""
                You are an HR interviewer.

                Candidate Name:
                {st.session_state.name}

                Experience:
                {st.session_state.experience}

                Skills:
                {st.session_state.skills}

                Interview for:
                {st.session_state.level}
                {st.session_state.position}

                Company:
                {st.session_state.company}

                Ask ONE interview question at a time.
                Keep questions concise.
                Stop after 5 candidate answers.
                """
            }
        ]

    # Display chat history
    for msg in st.session_state.messages:

        if msg["role"] != "system":

            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # User Input
    prompt = st.chat_input(
        "Your answer...",
        max_chars=1000
    )

    if prompt:

        # User Message
        st.session_state.messages.append(
            {
                "role": "user",
                "content": prompt
            }
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        st.session_state.user_message_count += 1

        # Generate next question only if under 5 answers
        if st.session_state.user_message_count < 5:

            with st.chat_message("assistant"):

                stream = client.chat.completions.create(
                    model=st.session_state.ollama_model,
                    messages=[
                        {
                            "role": m["role"],
                            "content": m["content"]
                        }
                        for m in st.session_state.messages
                    ],
                    stream=True
                )

                response = st.write_stream(stream)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": response
                }
            )

        else:
            st.session_state.chat_complete = True
            st.rerun()

# --------------------------------------------------
# Feedback Button
# --------------------------------------------------

if (
    st.session_state.chat_complete
    and not st.session_state.feedback_shown
):

    st.success("Interview Completed ✅")

    st.button(
        "Generate Feedback",
        on_click=show_feedback
    )

# --------------------------------------------------
# Feedback Screen
# --------------------------------------------------

if st.session_state.feedback_shown:

    st.subheader("Interview Feedback")

    conversation_history = "\n".join(
        [
            f"{m['role']}: {m['content']}"
            for m in st.session_state.messages
            if m["role"] != "system"
        ]
    )

    feedback_client = OpenAI(
        base_url=f"{OLLAMA_BASE_URL}/v1",
        api_key="ollama"
    )

    feedback_response = feedback_client.chat.completions.create(
        model=st.session_state.ollama_model,
        messages=[
            {
                "role": "system",
                "content":
                """
                You are an interview evaluator.

                Evaluate the candidate.

                Format:

                Overall Score: X/10

                Strengths:
                - point 1
                - point 2

                Areas for Improvement:
                - point 1
                - point 2

                Final Feedback:
                Detailed assessment.

                Do not ask any questions.
                """
            },
            {
                "role": "user",
                "content":
                f"Evaluate this interview:\n\n{conversation_history}"
            }
        ]
    )

    st.write(
        feedback_response
        .choices[0]
        .message
        .content
    )

    st.button(
        "Restart Interview",
        type="primary",
        on_click=restart_interview
    )