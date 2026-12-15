import streamlit as st

from src.bot import Bot

st.set_page_config(page_title="Al Noor General Hospital Assistant", page_icon="🏥")

st.title("Al Noor General Hospital Assistant")
st.caption(
    "I can help with appointments, department locations, opening hours and the "
    "tests we offer. I cannot give medical advice. In an emergency, call 998."
)

WELCOME = "Hello! Welcome to Al Noor General Hospital. How can I help you today?"


def start_new_chat():
    """Create a fresh bot and an empty chat history."""
    st.session_state.bot = Bot()
    st.session_state.messages = [
        {"role": "assistant", "content": WELCOME, "action": "answer"}
    ]


def show_message(message):
    """Draw one chat message. Emergency replies are shown in red."""
    with st.chat_message(message["role"]):
        if message.get("action") == "escalate_emergency":
            st.error(message["content"])
        else:
            st.markdown(message["content"])


# Keep one bot and the chat history for the whole browser session
if "bot" not in st.session_state:
    start_new_chat()

with st.sidebar:
    st.header("About")
    st.write(
        "This assistant answers non-clinical questions only. It never gives "
        "medical advice, and your name and phone number are not stored after "
        "the chat."
    )
    if st.button("Start a new chat"):
        start_new_chat()
        st.rerun()

for message in st.session_state.messages:
    show_message(message)

prompt = st.chat_input("Type your question here")
if prompt:
    user_message = {"role": "user", "content": prompt, "action": None}
    st.session_state.messages.append(user_message)
    show_message(user_message)

    with st.spinner("Thinking..."):
        result = st.session_state.bot.respond(prompt)

    bot_message = {
        "role": "assistant",
        "content": result["reply"],
        "action": result["action"],
    }
    st.session_state.messages.append(bot_message)
    show_message(bot_message)