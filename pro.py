import speech_recognition as sr
import webbrowser
import pyttsx3
import musicLib
import requests
import os
from openai import OpenAI
from gtts import gTTS
import pygame
import time
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(
    api_key=api_key
)

recognizer = sr.Recognizer()
engine = pyttsx3.init()
newsapi = "7a59b6814803451d808e0e2e1da51442"

# Conversation state
conversation_active = False
conversation_history = []


def speak_old(text):
    engine.say(text)
    engine.runAndWait()


def speak(text):
    tts = gTTS(text, slow=False)
    tts.save("voice.mp3")

    pygame.mixer.init()
    pygame.mixer.music.load("voice.mp3")
    pygame.mixer.music.play()

    while pygame.mixer.music.get_busy():
        time.sleep(0.1)

    pygame.mixer.music.unload()
    os.remove("voice.mp3")


def ask_jarvis(prompt: str) -> str:
    # Add to conversation history
    conversation_history.append({"role": "user", "content": prompt})

    # Build messages with history for context
    messages = [
        {
            "role": "system",
            "content": "You are Jarvis, a helpful personal assistant. Keep responses concise and conversational. After answering, ask if the user needs anything else or provide a relevant follow-up question.",
        }
    ]
    messages.extend(conversation_history[-6:])  # Keep last 6 messages for context

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
    )

    assistant_response = response.choices[0].message.content
    conversation_history.append({"role": "assistant", "content": assistant_response})

    return assistant_response


def listen_for_command(timeout=10):
    """Listen for user command with timeout"""
    try:
        with sr.Microphone() as source:
            print("Listening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=10)

        command = recognizer.recognize_google(audio)
        print(f"You said: {command}")
        return command.lower()

    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        print("Could not understand audio")
        return None
    except sr.RequestError as e:
        print(f"Speech API error: {e}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def processCommand(command):
    global conversation_active

    command = command.lower()
    print(f"Command received: {command}")

    # Check for exit commands
    if any(
        phrase in command
        for phrase in [
            "goodbye",
            "bye",
            "exit",
            "stop",
            "that's all",
            "nothing else",
            "no thanks",
        ]
    ):
        speak("Goodbye sir. Let me know if you need anything.")
        conversation_active = False
        conversation_history.clear()
        return

    # Check for commands
    if "open youtube" in command:
        speak("Opening YouTube. Anything else I can help with?")
        webbrowser.open("https://www.youtube.com")

    elif "open google" in command:
        speak("Opening Google. What else can I do for you?")
        webbrowser.open("https://www.google.com")

    elif "play" in command:
        song = command.split("play", 1)[1].strip()
        if song in musicLib.music:
            speak(f"Playing {song}. Need anything else?")
            webbrowser.open(musicLib.music[song])
        else:
            speak("Sorry, I don't know that song. What else would you like?")

    elif "news" in command:
        speak("Here are the latest news headlines.")
        r = requests.get(
            f"https://newsapi.org/v2/top-headlines?sources=bbc-news&apiKey={newsapi}"
        )
        if r.status_code == 200:
            news_data = r.json()
            articles = news_data.get("articles", [])[:5]
            for i, article in enumerate(articles, start=1):
                speak(f"Headline {i}: {article['title']}")
            speak("Would you like to hear more or need something else?")
        else:
            speak(
                "Sorry, I could not fetch the news right now. Anything else I can help with?"
            )

    else:
        # Use AI for general conversation
        output = ask_jarvis(command)
        speak(output)


def conversation_mode():
    """Handle continuous conversation after wake word"""
    global conversation_active

    conversation_active = True
    speak("Yes sir")

    while conversation_active:
        command = listen_for_command(timeout=15)

        if command is None:
            # No response detected
            speak("Sir, are you still there?")
            command = listen_for_command(timeout=10)

            if command is None:
                speak("I'll be here if you need me.")
                conversation_active = False
                conversation_history.clear()
                break

        processCommand(command)


if __name__ == "__main__":
    speak("Initializing Jarvis ...")

    while True:
        if not conversation_active:
            print("\nListening for wake word 'Jarvis'...")

        try:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=3)

            word = recognizer.recognize_google(audio)
            print("Heard:", word)

            if "jarvis" in word.lower() and not conversation_active:
                conversation_mode()

        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except sr.RequestError as e:
            print(f"Speech API error: {e}")
        except Exception as e:
            print(f"Error: {e}")
