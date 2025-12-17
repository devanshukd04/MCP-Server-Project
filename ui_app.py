import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import json
import speech_recognition as sr
import threading
from datetime import date, timedelta

from leave_tools import (
    get_leave_balance,
    apply_leave,
    get_leave_history,
)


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


class OllamaQueryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ollama Query Assistant")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")
        
        # Initialize speech recognizer
        self.recognizer = sr.Recognizer()
        self.is_listening = False
        self.microphone = None
        self.stop_listening = threading.Event()
        
        # Set up the API URL
        self.url = "http://localhost:11434/api/chat"
        self.model = "llama2"  # Default model
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container with padding
        main_frame = tk.Frame(self.root, bg="#f0f0f0", padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = tk.Label(
            main_frame,
            text="Ollama Query Assistant",
            font=("Arial", 24, "bold"),
            bg="#f0f0f0",
            fg="#333333"
        )
        title_label.pack(pady=(0, 20))
        
        # Model selection frame
        model_frame = tk.Frame(main_frame, bg="#f0f0f0")
        model_frame.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(
            model_frame,
            text="Model:",
            font=("Arial", 12),
            bg="#f0f0f0",
            fg="#333333"
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.model_label = tk.Label(
            model_frame,
            text=self.model,
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#2196F3"
        )
        self.model_label.pack(side=tk.LEFT)
        
        # Input frame
        input_frame = tk.Frame(main_frame, bg="#f0f0f0")
        input_frame.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(
            input_frame,
            text="Enter your query:",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#333333"
        ).pack(anchor=tk.W, pady=(0, 5))
        
        # Text input area
        self.input_text = scrolledtext.ScrolledText(
            input_frame,
            height=4,
            font=("Arial", 11),
            wrap=tk.WORD,
            relief=tk.SOLID,
            borderwidth=1
        )
        self.input_text.pack(fill=tk.X, pady=(0, 10))
        
        # Buttons frame
        buttons_frame = tk.Frame(input_frame, bg="#f0f0f0")
        buttons_frame.pack(fill=tk.X)
        
        # Voice input button
        self.voice_button = tk.Button(
            buttons_frame,
            text="🎤 Record",
            font=("Arial", 11, "bold"),
            bg="#4CAF50",
            fg="white",
            activebackground="#45a049",
            activeforeground="white",
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            command=self.start_voice_input
        )
        self.voice_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Stop recording button (initially hidden)
        self.stop_button = tk.Button(
            buttons_frame,
            text="⏹ Stop",
            font=("Arial", 11, "bold"),
            bg="#f44336",
            fg="white",
            activebackground="#da190b",
            activeforeground="white",
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            command=self.stop_voice_input
        )
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_button.pack_forget()  # Hide initially
        
        # Submit button
        self.submit_button = tk.Button(
            buttons_frame,
            text="Send Query",
            font=("Arial", 11, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#0b7dda",
            activeforeground="white",
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            command=self.send_query
        )
        self.submit_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Clear button
        clear_button = tk.Button(
            buttons_frame,
            text="Clear",
            font=("Arial", 11),
            bg="#757575",
            fg="white",
            activebackground="#616161",
            activeforeground="white",
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            command=self.clear_input
        )
        clear_button.pack(side=tk.LEFT)
        
        # Status label
        self.status_label = tk.Label(
            input_frame,
            text="",
            font=("Arial", 10),
            bg="#f0f0f0",
            fg="#666666"
        )
        self.status_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Response frame
        response_frame = tk.Frame(main_frame, bg="#f0f0f0")
        response_frame.pack(fill=tk.BOTH, expand=True, pady=(15, 0))
        
        tk.Label(
            response_frame,
            text="Response:",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#333333"
        ).pack(anchor=tk.W, pady=(0, 5))
        
        # Response display area
        self.response_text = scrolledtext.ScrolledText(
            response_frame,
            height=15,
            font=("Arial", 11),
            wrap=tk.WORD,
            relief=tk.SOLID,
            borderwidth=1,
            state=tk.DISABLED,
            bg="#ffffff"
        )
        self.response_text.pack(fill=tk.BOTH, expand=True)
        
    def start_voice_input(self):
        """Start voice input in a separate thread"""
        if self.is_listening:
            self.status_label.config(text="Already listening...", fg="#ff9800")
            return
            
        self.is_listening = True
        self.stop_listening.clear()
        
        # Update UI - hide record button, show stop button
        self.voice_button.pack_forget()
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10), before=self.submit_button)
        self.status_label.config(text="Recording... Click Stop when done!", fg="#4CAF50")
        
        # Run voice recognition in a separate thread to avoid blocking UI
        thread = threading.Thread(target=self.recognize_voice)
        thread.daemon = True
        thread.start()
    
    def stop_voice_input(self):
        """Stop voice recording"""
        if not self.is_listening:
            return
            
        self.stop_listening.set()
        self.status_label.config(text="Stopping recording...", fg="#ff9800")
        
    def recognize_voice(self):
        """Recognize voice input"""
        full_text = []
        try:
            self.microphone = sr.Microphone()
            with self.microphone as source:
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                
                self.root.after(0, lambda: self.status_label.config(
                    text="Recording... Speak now! Click Stop when done.", fg="#4CAF50"
                ))
                
                # Listen in chunks until stop is requested
                # This allows more responsive stopping
                while not self.stop_listening.is_set():
                    try:
                        # Listen for a phrase (5 seconds max per phrase)
                        # This allows checking stop event more frequently
                        audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=5)
                        
                        # Check if stop was requested
                        if self.stop_listening.is_set():
                            break
                        
                        # Recognize the phrase
                        self.root.after(0, lambda: self.status_label.config(
                            text="Processing audio...", fg="#2196F3"
                        ))
                        phrase = self.recognizer.recognize_google(audio)
                        full_text.append(phrase)
                        
                        # Update status
                        current_text = " ".join(full_text)
                        self.root.after(0, lambda t=current_text: self.status_label.config(
                            text=f"Recording... (Captured: {t[:50]}...)", fg="#4CAF50"
                        ))
                        
                    except sr.WaitTimeoutError:
                        # No speech detected in this chunk, continue listening
                        if self.stop_listening.is_set():
                            break
                        continue
                    except sr.UnknownValueError:
                        # Could not understand this chunk, continue
                        continue
                    except sr.RequestError as e:
                        if not self.stop_listening.is_set():
                            self.root.after(0, self.voice_input_error, 
                                          f"Error with speech recognition service: {e}")
                        return
                
                # Check if we have any text to process
                if self.stop_listening.is_set() and not full_text:
                    self.root.after(0, self.voice_input_cancelled)
                    return
                
                if not full_text:
                    if not self.stop_listening.is_set():
                        self.root.after(0, self.voice_input_error, 
                                      "No speech detected. Please try again.")
                    return
                
                # Combine all phrases
                user_input = " ".join(full_text)
                
                # Update UI in main thread
                self.root.after(0, self.update_voice_input, user_input)
            
        except Exception as e:
            if not self.stop_listening.is_set():
                self.root.after(0, self.voice_input_error, 
                              f"Error accessing microphone: {e}")
        finally:
            self.is_listening = False
            self.microphone = None
            self.root.after(0, self.reset_voice_buttons)
    
    def update_voice_input(self, text):
        """Update the input field with recognized text"""
        self.input_text.delete(1.0, tk.END)
        self.input_text.insert(1.0, text)
        self.status_label.config(text=f"Recognized: {text}", fg="#4CAF50")
        
    def voice_input_error(self, error_msg):
        """Handle voice input errors"""
        self.status_label.config(text=error_msg, fg="#f44336")
        messagebox.showerror("Voice Input Error", error_msg)
        
    def reset_voice_buttons(self):
        """Reset voice buttons to normal state"""
        # Hide stop button, show record button
        self.stop_button.pack_forget()
        self.voice_button.pack(side=tk.LEFT, padx=(0, 10), before=self.submit_button)
        self.voice_button.config(state=tk.NORMAL, text="🎤 Record")
    
    def voice_input_cancelled(self):
        """Handle voice input cancellation"""
        self.status_label.config(text="Recording cancelled.", fg="#ff9800")
        
    def clear_input(self):
        """Clear the input field"""
        self.input_text.delete(1.0, tk.END)
        self.status_label.config(text="", fg="#666666")
        
    def send_query(self):
        """Send query to Ollama API"""
        user_input = self.input_text.get(1.0, tk.END).strip()
        
        if not user_input:
            messagebox.showwarning("Empty Input", "Please enter a query or use voice input.")
            return
        
        # Get model name
        model = self.model
        
        # Disable buttons during request
        self.submit_button.config(state=tk.DISABLED)
        self.voice_button.config(state=tk.DISABLED)
        if self.is_listening:
            self.stop_button.config(state=tk.DISABLED)
        self.status_label.config(text="Sending query...", fg="#2196F3")
        
        # Clear previous response
        self.response_text.config(state=tk.NORMAL)
        self.response_text.delete(1.0, tk.END)
        self.response_text.config(state=tk.DISABLED)
        
        # Send request in a separate thread
        thread = threading.Thread(target=self.query_ollama, args=(user_input, model))
        thread.daemon = True
        thread.start()
        
    def query_ollama(self, user_input, model):
        """Query Ollama API, optionally using leave-management tools first."""
        tool_context = route_leave_query(user_input)

        if tool_context:
            augmented_input = (
                f"{tool_context}\n\n"
                "Using the tool result above, answer the user's question.\n\n"
                f"User question: {user_input}, for Leaves consider it is always 1 day leave only"
            )
        else:
            augmented_input = user_input

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": augmented_input}]
        }
        
        try:
            response = requests.post(self.url, json=payload, stream=True, timeout=30)
            if response.status_code == 200:
                self.root.after(0, lambda: self.status_label.config(text="Receiving response...", fg="#4CAF50"))
                
                for line in response.iter_lines(decode_unicode=True):
                    if line:
                        try:
                            json_data = json.loads(line)
                            if "message" in json_data and "content" in json_data["message"]:
                                content = json_data["message"]["content"]
                                # Update UI incrementally
                                self.root.after(0, self.append_response, content)
                        except json.JSONDecodeError:
                            continue
                
                self.root.after(0, self.query_success)
            else:
                error_msg = f"Error: {response.status_code}\n{response.text}"
                self.root.after(0, self.query_error, error_msg)
                
        except requests.exceptions.RequestException as e:
            self.root.after(0, self.query_error, f"Connection error: {e}")
        except Exception as e:
            self.root.after(0, self.query_error, f"Unexpected error: {e}")
        finally:
            self.root.after(0, self.reset_buttons)
    
    def append_response(self, content):
        """Append content to response text area"""
        self.response_text.config(state=tk.NORMAL)
        self.response_text.insert(tk.END, content)
        self.response_text.see(tk.END)
        self.response_text.config(state=tk.DISABLED)
        self.root.update_idletasks()
    
    def query_success(self):
        """Handle successful query"""
        self.status_label.config(text="Response received!", fg="#4CAF50")
        
    def query_error(self, error_msg):
        """Handle query errors"""
        self.status_label.config(text="Error occurred", fg="#f44336")
        self.response_text.config(state=tk.NORMAL)
        self.response_text.insert(1.0, f"Error: {error_msg}")
        self.response_text.config(state=tk.DISABLED)
        messagebox.showerror("Query Error", error_msg)
        
    def reset_buttons(self):
        """Reset buttons to normal state"""
        self.submit_button.config(state=tk.NORMAL)
        if not self.is_listening:
            self.voice_button.config(state=tk.NORMAL)
        if self.is_listening:
            self.stop_button.config(state=tk.NORMAL)

def main():
    root = tk.Tk()
    app = OllamaQueryApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

