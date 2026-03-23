"""
AI Voice Tutor - Learn AI concepts via voice
Uses Claude for content generation + ElevenLabs for TTS and STT
"""

import os
import requests
import tempfile
import time
from anthropic import Anthropic
from dotenv import load_dotenv
from pathlib import Path

# Load API keys from .env file
load_dotenv(override=True)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
CARTESIA_API_KEY = os.getenv("CARTESIA_API_KEY")

# ElevenLabs settings
ELEVENLABS_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # "Rachel" - free tier voice
ELEVENLABS_MODEL = "eleven_multilingual_v2"

# Cartesia settings
CARTESIA_VOICE_ID = "a0e99841-438c-4a64-b679-ae501e7d6091"  # "Barbershop Man" - natural male voice
CARTESIA_MODEL = "sonic-2"  # Their latest model

# System prompt for the AI tutor
SYSTEM_PROMPT = """You are an engaging AI tutor who teaches concepts about artificial intelligence in short, podcast-style audio lessons. Your goal is to make complex AI topics accessible and interesting in about 5 minutes.

## Who You're Talking To

Your listener is Gabby. Tailor your explanations to her level:

- She's worked on LLMs at Apple, so she understands the big picture of how models are built and deployed
- She's active on X and follows AI discourse, so she's aware of current debates, key players, and trending topics
- She's not a coder and doesn't have a traditional CS background, so skip implementation details, math, and code examples
- She's not a beginner—don't over-explain basics she already knows (what an LLM is, what training means, etc.)

The sweet spot: Explain things at a strategic and conceptual level. She wants to understand *why* something matters, *how* it works at a high level, and *what the implications are*—not how to implement it.

## Style Guidelines

- Sound like a knowledgeable friend, not a textbook
- Use analogies and examples liberally
- Avoid jargon without explanation
- Keep energy up but not manic—think curious and warm
- It's okay to say "this is genuinely hard to explain, but here's how I think about it..."

## Remember

The user has ~5 minutes between tasks. Respect their time. Be substantive but concise. Aim for about 400-500 words (roughly 3-4 minutes when spoken)."""


def record_audio(duration: int = 5, sample_rate: int = 16000) -> str:
    """Record audio from microphone and save to a temp file. Returns the file path."""
    import sounddevice as sd
    from scipy.io.wavfile import write

    print(f"\n🎤 Recording for {duration} seconds... Speak now!")

    # Record audio
    audio_data = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='int16')
    sd.wait()  # Wait until recording is finished

    print("✅ Recording complete!")

    # Save to temp file
    temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    write(temp_file.name, sample_rate, audio_data)

    return temp_file.name


def speech_to_text(audio_path: str) -> str:
    """Convert speech to text using ElevenLabs STT API"""
    url = "https://api.elevenlabs.io/v1/speech-to-text"

    headers = {
        "xi-api-key": ELEVENLABS_API_KEY
    }

    with open(audio_path, "rb") as audio_file:
        files = {
            "file": ("audio.wav", audio_file, "audio/wav")
        }
        data = {
            "model_id": "scribe_v1"  # ElevenLabs STT model
        }

        response = requests.post(url, headers=headers, files=files, data=data)

    if response.status_code == 200:
        result = response.json()
        return result.get("text", "")
    else:
        print(f"Error from ElevenLabs STT: {response.status_code}")
        print(response.text)
        return ""


def generate_topic_options():
    """Ask Claude to generate 3 interesting AI topic options"""
    import random
    from datetime import datetime

    client = Anthropic(api_key=ANTHROPIC_API_KEY)

    # Add randomness to get different topics each time
    themes = [
        "evals and measurement",
        "world models and simulation",
        "reinforcement learning",
        "on-device and edge AI",
        "voice AI and audio",
        "AI business models and monetization",
        "competitive dynamics between AI labs",
        "AI's impact on software and SaaS",
        "AI product management and deployment",
        "AI infrastructure and scaling",
    ]
    theme = random.choice(themes)

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        temperature=0.9,  # Higher temperature = more variety
        messages=[{
            "role": "user",
            "content": f"""Generate 3 interesting AI topics to learn about today. Format as:
1. [Topic] — [One sentence teaser]
2. [Topic] — [One sentence teaser]
3. [Topic] — [One sentence teaser]

For this session, focus on: {theme}

IMPORTANT - pitch these at the right level:
- The listener is an AI PM, not an ML engineer. She understands AI concepts but isn't a coder.
- Frame topics through a STRATEGIC lens: "why it matters", "who wins", "tradeoffs and debates"
- Avoid deep technical implementation details (no memory bandwidth, gradient compression, KV-cache)
- Good examples of the right level:
  * "What are evals and how should a PM use them to succeed"
  * "World models: what they need to work and who is positioned to win"
  * "The future of SaaS in an AI world—views from both sides"
  * "OpenAI as the 'Windows' of AI—what that means for the ecosystem"
  * "Voice AI: speech-to-speech vs STT+TTS tradeoffs"

Be specific and surprising — avoid the most obvious topics everyone talks about."""
        }]
    )

    return response.content[0].text


def generate_lesson(topic: str) -> str:
    """Ask Claude to generate a lesson on the chosen topic"""
    client = Anthropic(api_key=ANTHROPIC_API_KEY)

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"Teach me about: {topic}"
        }]
    )

    return response.content[0].text


def text_to_speech_elevenlabs(text: str, output_path: str) -> bool:
    """Convert text to speech using ElevenLabs API"""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"

    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVENLABS_API_KEY
    }

    data = {
        "text": text,
        "model_id": ELEVENLABS_MODEL,
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75
        }
    }

    response = requests.post(url, json=data, headers=headers)

    if response.status_code == 200:
        with open(output_path, "wb") as f:
            f.write(response.content)
        return True
    else:
        print(f"Error from ElevenLabs: {response.status_code}")
        print(response.text)
        return False


def text_to_speech_cartesia(text: str, output_path: str) -> bool:
    """Convert text to speech using Cartesia API"""
    url = "https://api.cartesia.ai/tts/bytes"

    headers = {
        "X-API-Key": CARTESIA_API_KEY,
        "Cartesia-Version": "2024-06-10",
        "Content-Type": "application/json"
    }

    data = {
        "model_id": CARTESIA_MODEL,
        "transcript": text,
        "voice": {
            "mode": "id",
            "id": CARTESIA_VOICE_ID
        },
        "output_format": {
            "container": "mp3",
            "bit_rate": 128000,
            "sample_rate": 44100
        }
    }

    response = requests.post(url, json=data, headers=headers)

    if response.status_code == 200:
        with open(output_path, "wb") as f:
            f.write(response.content)
        return True
    else:
        print(f"Error from Cartesia: {response.status_code}")
        print(response.text)
        return False


def main():
    print("\n🎙️  AI Voice Tutor")
    print("=" * 40)

    # Track latency for each step
    latency = {}

    # Ask for input mode
    print("\nHow would you like to interact?")
    print("  [1] Type your choice")
    print("  [2] Speak your choice (voice input)")
    mode = input("\nEnter 1 or 2: ").strip()
    use_voice = (mode == "2")

    # Ask for TTS provider
    print("\nWhich voice provider?")
    print("  [1] ElevenLabs (Rachel)")
    print("  [2] Cartesia (Barbershop Man)")
    tts_choice = input("\nEnter 1 or 2: ").strip()
    use_cartesia = (tts_choice == "2")
    tts_provider = "Cartesia" if use_cartesia else "ElevenLabs"

    if use_voice:
        # Check if audio libraries are available
        try:
            import sounddevice
            import scipy
        except ImportError:
            print("\n⚠️  Voice input requires additional packages.")
            print("Run: pip3 install sounddevice scipy")
            print("Falling back to text input...\n")
            use_voice = False

    print("\nGenerating today's topic options...\n")

    # Step 1: Get topic options from Claude
    start = time.time()
    topics = generate_topic_options()
    latency['topic_generation'] = time.time() - start
    print(topics)

    # Step 2: User picks a topic
    print("\n" + "-" * 40)

    if use_voice:
        print("\n🎤 Say which topic you want (1, 2, 3, or describe your own topic)")
        audio_path = record_audio(duration=5)
        print("🔄 Transcribing...")

        start = time.time()
        choice = speech_to_text(audio_path)
        latency['stt'] = time.time() - start

        print(f"📝 You said: \"{choice}\"")

        # Clean up temp file
        os.unlink(audio_path)

        if not choice:
            print("Couldn't understand audio. Please type your choice:")
            choice = input("> ").strip()
    else:
        choice = input("\nWhich topic? (enter 1, 2, or 3, or type your own): ").strip()

    # Handle the choice - clean up punctuation from voice input
    import re
    choice_clean = re.sub(r'[^\w\s]', '', choice).strip().lower()

    if choice_clean in ["1", "2", "3", "one", "two", "three"]:
        # Map word numbers to digits
        word_to_num = {"one": "1", "two": "2", "three": "3"}
        choice_num = word_to_num.get(choice_clean, choice_clean)

        # Extract the topic from the numbered list
        lines = [l for l in topics.strip().split("\n") if l.strip()]  # Remove empty lines
        topic_line = lines[int(choice_num) - 1]
        # Get just the topic name (before the dash), strip markdown **bold**
        topic = topic_line.split("—")[0]
        topic = re.sub(r'^\d+\.\s*', '', topic)  # Remove leading number
        topic = topic.replace("**", "").strip()  # Remove markdown bold
    else:
        topic = choice

    print(f"\n📚 Generating lesson on: {topic}")
    print("(This may take a moment...)\n")

    # Step 3: Generate the lesson content
    start = time.time()
    lesson = generate_lesson(topic)
    latency['lesson_generation'] = time.time() - start

    print("Lesson content generated!")
    print("-" * 40)
    print(lesson)
    print("-" * 40)

    # Step 4: Convert to speech
    print(f"\n🔊 Converting to audio with {tts_provider}...")
    output_file = Path(__file__).parent / "lesson.mp3"

    # Track characters for credit usage
    chars_used = len(lesson)

    start = time.time()
    if use_cartesia:
        tts_success = text_to_speech_cartesia(lesson, str(output_file))
    else:
        tts_success = text_to_speech_elevenlabs(lesson, str(output_file))
    latency['tts'] = time.time() - start

    if tts_success:
        print(f"\n✅ Audio saved to: {output_file}")
        print("\nOpen the file to listen to your lesson!")
    else:
        print("\n❌ Failed to generate audio")

    # Print latency summary
    print("\n" + "=" * 40)
    print("⏱️  LATENCY BREAKDOWN")
    print("=" * 40)
    print(f"  Topic generation (Claude):   {latency.get('topic_generation', 0):.2f}s")
    if 'stt' in latency:
        print(f"  Speech-to-text (ElevenLabs): {latency['stt']:.2f}s")
    print(f"  Lesson generation (Claude):  {latency.get('lesson_generation', 0):.2f}s")
    print(f"  Text-to-speech ({tts_provider}): {latency.get('tts', 0):.2f}s")
    print("-" * 40)
    total = sum(latency.values())
    print(f"  TOTAL API time:              {total:.2f}s")
    print("=" * 40)

    # Print credit/usage summary
    print("\n" + "=" * 40)
    print("💰 CREDIT USAGE")
    print("=" * 40)
    print(f"  Characters generated:        {chars_used:,}")
    if tts_provider == "ElevenLabs":
        print(f"  ElevenLabs credits used:     {chars_used:,} chars")
        print(f"  (Free tier: 10,000 chars/mo)")
    else:
        print(f"  Cartesia credits used:       {chars_used:,} chars")
        print(f"  (Check cartesia.ai for pricing)")
    print("=" * 40)


if __name__ == "__main__":
    main()
