"""
AI Voice Tutor - Streamlit Frontend
Simple web UI for the voice AI tutor
"""

import streamlit as st
import time
from pathlib import Path

# Import functions from our tutor module
from tutor import (
    generate_topic_options,
    generate_lesson,
    text_to_speech_elevenlabs,
    text_to_speech_cartesia,
)

# Page config
st.set_page_config(
    page_title="AI Voice Tutor",
    page_icon="🎙️",
    layout="centered"
)

# Title
st.title("🎙️ AI Voice Tutor")
st.markdown("Learn AI concepts in ~5 minute audio lessons")

st.divider()

# Settings in sidebar
with st.sidebar:
    st.header("⚙️ Settings")

    tts_provider = st.selectbox(
        "Voice Provider",
        ["ElevenLabs (Rachel)", "Cartesia (Barbershop Man)"],
        index=1  # Default to Cartesia
    )
    use_cartesia = "Cartesia" in tts_provider

    st.divider()
    st.markdown("**About**")
    st.markdown("Built with Claude + ElevenLabs/Cartesia")

# Initialize session state
if "topics" not in st.session_state:
    st.session_state.topics = None
if "lesson" not in st.session_state:
    st.session_state.lesson = None
if "audio_path" not in st.session_state:
    st.session_state.audio_path = None
if "latency" not in st.session_state:
    st.session_state.latency = {}

# Step 1: Generate Topics
st.subheader("1️⃣ Get Today's Topics")

if st.button("🎲 Generate New Topics", use_container_width=True):
    with st.spinner("Generating topic options..."):
        start = time.time()
        st.session_state.topics = generate_topic_options()
        st.session_state.latency["topic_generation"] = time.time() - start
        # Reset downstream state
        st.session_state.lesson = None
        st.session_state.audio_path = None

# Show topics if we have them
if st.session_state.topics:
    st.markdown("**Today's options:**")
    st.markdown(st.session_state.topics)

    st.divider()

    # Step 2: Choose Topic
    st.subheader("2️⃣ Choose Your Topic")

    topic_choice = st.radio(
        "Select a topic:",
        ["1", "2", "3", "Custom"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if topic_choice == "Custom":
        custom_topic = st.text_input("Enter your own topic:")
        selected_topic = custom_topic
    else:
        # Parse the topic from the generated list
        import re
        lines = [l for l in st.session_state.topics.strip().split("\n") if l.strip()]
        try:
            topic_line = lines[int(topic_choice) - 1]
            selected_topic = topic_line.split("—")[0]
            selected_topic = re.sub(r'^\d+\.\s*', '', selected_topic)
            selected_topic = selected_topic.replace("**", "").strip()
        except (IndexError, ValueError):
            selected_topic = ""

    if selected_topic:
        st.info(f"📚 Selected: **{selected_topic}**")

    st.divider()

    # Step 3: Generate Lesson
    st.subheader("3️⃣ Generate Lesson")

    if st.button("🎓 Generate Lesson", use_container_width=True, disabled=not selected_topic):
        with st.spinner("Claude is preparing your lesson..."):
            start = time.time()
            st.session_state.lesson = generate_lesson(selected_topic)
            st.session_state.latency["lesson_generation"] = time.time() - start
            st.session_state.audio_path = None  # Reset audio

# Show lesson if we have it
if st.session_state.lesson:
    with st.expander("📖 Lesson Text", expanded=False):
        st.markdown(st.session_state.lesson)

    st.divider()

    # Step 4: Generate Audio
    st.subheader("4️⃣ Listen")

    provider_name = "Cartesia" if use_cartesia else "ElevenLabs"

    if st.button(f"🔊 Generate Audio ({provider_name})", use_container_width=True):
        with st.spinner(f"Converting to speech with {provider_name}..."):
            output_path = Path(__file__).parent / "lesson.mp3"

            start = time.time()
            if use_cartesia:
                success = text_to_speech_cartesia(st.session_state.lesson, str(output_path))
            else:
                success = text_to_speech_elevenlabs(st.session_state.lesson, str(output_path))
            st.session_state.latency["tts"] = time.time() - start

            if success:
                st.session_state.audio_path = str(output_path)
            else:
                st.error("Failed to generate audio. Check your API quota.")

# Show audio player if we have audio
if st.session_state.audio_path:
    st.audio(st.session_state.audio_path, format="audio/mp3")

    st.divider()

    # Stats
    st.subheader("📊 Stats")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**⏱️ Latency**")
        for step, duration in st.session_state.latency.items():
            label = step.replace("_", " ").title()
            st.text(f"{label}: {duration:.2f}s")
        total = sum(st.session_state.latency.values())
        st.text(f"Total: {total:.2f}s")

    with col2:
        st.markdown("**💰 Credits Used**")
        chars = len(st.session_state.lesson)
        st.text(f"Characters: {chars:,}")
        if use_cartesia:
            st.text("Provider: Cartesia")
        else:
            st.text("Provider: ElevenLabs")
            st.text("(Free tier: 10k chars/mo)")
