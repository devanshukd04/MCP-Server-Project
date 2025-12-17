import json
from datetime import date, timedelta

import requests
import speech_recognition as sr

from leave_tools import (
    get_leave_balance,
    apply_leave,
    get_leave_history,
)


# Set up the base URL for the local Ollama API
url = "http://localhost:11434/api/chat"

# Initialize the speech recognizer
recognizer = sr.Recognizer()


def route_leave_query(user_input: str) -> str | None:
    """
    Very simple router that decides whether to call a leave-management tool
    based on keywords in the user's input.

    Returns a string description of the tool result if a tool was used,
    otherwise None.
    """
    text = user_input.lower()

    # crude extraction of employee id (e.g. "e001" or "E001")
    employee_id = None
    for token in user_input.split():
        if token.upper().startswith("E") and token[1:].isdigit():
            employee_id = token.upper()
            break

    # default id if none provided
    if employee_id is None:
        employee_id = "E001"

    if "balance" in text or "how many leave days" in text:
        tool_result = get_leave_balance(employee_id)
        return f"[Tool get_leave_balance] {tool_result}"

    if "apply" in text and "leave" in text:
        # Try to find a custom date in the text (YYYY-MM-DD).
        custom_date = None
        for token in user_input.replace(",", " ").split():
            token = token.strip()
            if len(token) == 10 and token[4] == "-" and token[7] == "-":
                # Very light validation, rely on backend if it's invalid.
                custom_date = token
                break

        if custom_date is None:
            # If no date specified, use the next working day (skip Sat/Sun).
            next_day = date.today() + timedelta(days=1)
            while next_day.weekday() >= 5:  # 5 = Saturday, 6 = Sunday
                next_day += timedelta(days=1)
            leave_dates = [next_day.isoformat()]
        else:
            leave_dates = [custom_date]

        tool_result = apply_leave(employee_id, leave_dates)
        return f"[Tool apply_leave] {tool_result}"

    if "history" in text or "past leaves" in text:
        tool_result = get_leave_history(employee_id)
        return f"[Tool get_leave_history] {tool_result}"

    return None


def main() -> None:
    # Get voice or text input from the user
    print("Listening... Speak your query:")
    try:
        with sr.Microphone() as source:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=2)
            # Listen for audio input
            audio = recognizer.listen(source, timeout=10)

        # Recognize speech using Google's speech recognition (requires internet)
        user_input = recognizer.recognize_google(audio)
        print(f"You said: {user_input}")
    except sr.WaitTimeoutError:
        print("No speech detected. Please try again.")
        return
    except sr.UnknownValueError:
        print("Could not understand the audio. Please try again.")
        return
    except sr.RequestError as e:
        print(f"Error with speech recognition service: {e}")
        print("Falling back to text input...")
        user_input = input("Enter your query: ")
    except Exception as e:
        print(f"Error accessing microphone: {e}")
        print("Falling back to text input...")
        user_input = input("Enter your query: ")

    # Optionally run through the simple "agent" router
    tool_context = route_leave_query(user_input)

    if tool_context:
        augmented_input = (
            f"{tool_context}\n\n"
            "Using the tool result above, answer the user's question.\n\n"
            f"User question: {user_input}"
        )
    else:
        augmented_input = user_input

    # Define the payload (your input prompt)
    payload = {
        "model": "llama2",  # Replace with the model name you're using
        "messages": [{"role": "user", "content": augmented_input}],
    }

    # Send the HTTP POST request with streaming enabled
    response = requests.post(url, json=payload, stream=True)

    # Check the response status
    if response.status_code == 200:
        print("Streaming response from Ollama:")
        for line in response.iter_lines(decode_unicode=True):
            if line:  # Ignore empty lines
                try:
                    # Parse each line as a JSON object
                    json_data = json.loads(line)
                    # Extract and print the assistant's message content
                    if "message" in json_data and "content" in json_data["message"]:
                        print(json_data["message"]["content"], end="")
                except json.JSONDecodeError:
                    print(f"\nFailed to parse line: {line}")
        print()  # Ensure the final output ends with a newline
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    main()