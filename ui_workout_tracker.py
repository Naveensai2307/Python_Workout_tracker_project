import requests
import os
import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime

# ---------------------------- NLP-POWERED WORKOUT TRACKER ------------------------------- #
def get_exercise_description():
    root = tk.Tk()
    root.withdraw()  # Hide main window
    
    # Create custom dialog with better prompting
    user_input = simpledialog.askstring(
        "Workout Tracker 🤖",
        "What did you do today?\nExamples:\n- 'Ran 5k in 30 minutes'\n- 'Swam 20 laps'\n- '45 minute weight training session'",
        parent=root
    )
    root.destroy()
    return user_input

# ---------------------------- API CONFIGURATION ------------------------------- #
# Environment variables for security
def prompt_env(var_name, title, prompt_text, is_password=False):
    """Return environment variable value or prompt the user (GUI) if missing."""
    val = os.environ.get(var_name)
    if val:
        return val

    root = tk.Tk()
    root.withdraw()
    try:
        if is_password:
            v = simpledialog.askstring(title, prompt_text, show='*', parent=root)
        else:
            v = simpledialog.askstring(title, prompt_text, parent=root)
    finally:
        root.destroy()

    if v:
        os.environ[var_name] = v
    return v

# Read or prompt for required environment variables (safer for local runs)
# Support a mock mode to allow running the script without real API keys/endpoints
MOCK_API = os.environ.get('MOCK_API') == '1'
if MOCK_API:
    print('NOTE: Running in MOCK mode; external API calls will be simulated.')
    NUTRITIONIX_APP_ID = 'mock'
    NUTRITIONIX_API_KEY = 'mock'
    NUTRITIONIX_ENDPOINT = 'mock'
    SHEETY_ENDPOINT = 'mock'
else:
    NUTRITIONIX_APP_ID = prompt_env('x_app_id', 'Nutritionix App ID', 'Enter your Nutritionix App ID:')
    NUTRITIONIX_API_KEY = prompt_env('x_app_key', 'Nutritionix API Key', 'Enter your Nutritionix API Key:', is_password=True)
    NUTRITIONIX_ENDPOINT = prompt_env('nuti_url', 'Nutritionix Endpoint', 'Enter the Nutritionix NLP endpoint URL (e.g. https://trackapi.nutritionix.com/v2/natural/exercise)')
    SHEETY_ENDPOINT = prompt_env('Sheety_url', 'Sheety Endpoint', 'Enter the Sheety API URL for your sheet')

headers = {
    'x-app-id': NUTRITIONIX_APP_ID,
    'x-app-key': NUTRITIONIX_API_KEY,
}

# Optional Sheety basic-auth credentials (read from env if present)
SHEETY_USER = os.environ.get('SHEETY_USER')
SHEETY_PASS = os.environ.get('SHEETY_PASS')

# ---------------------------- NLP PROCESSING ------------------------------- #
# Get natural language input through GUI unless provided via environment for non-GUI runs
exercise_query = os.environ.get('EXERCISE_TEXT') or get_exercise_description()

if exercise_query:  # Only proceed if user provided input
    # Nutritionix's NLP parses natural language into structured data
    nutritionix_params = {
        'gender': 'male',
        'weight_kg': 85,
        'height_cm': 180.33,
        'age': 25,
        'query': exercise_query
    }

    # Get exercise data from Nutritionix API (or mock)
    if MOCK_API or NUTRITIONIX_ENDPOINT == 'mock':
        print('Simulating Nutritionix response for query:', nutritionix_params['query'])
        exercise_data = {
            'exercises': [
                {
                    'name': 'running',
                    'duration_min': 30,
                    'nf_calories': 300
                }
            ]
        }
    else:
        # Validate endpoints/keys before calling external APIs
        if not NUTRITIONIX_ENDPOINT or not NUTRITIONIX_APP_ID or not NUTRITIONIX_API_KEY:
            messagebox.showerror('Configuration error', 'Nutritionix configuration is missing. Please provide App ID, API key and endpoint.')
            raise SystemExit('Missing Nutritionix configuration')

        try:
            response = requests.post(
                url=NUTRITIONIX_ENDPOINT,
                json=nutritionix_params,
                headers=headers,
                timeout=15
            )
            response.raise_for_status()
            exercise_data = response.json()
        except Exception as e:
            messagebox.showerror('Request error', f'Failed to contact Nutritionix API:\n{e}')
            raise

    # ---------------------------- DATA LOGGING ------------------------------- #
    # Prepare timestamp
    today = datetime.now()
    
    # Log to Google Sheets via Sheety (or simulate logging)
    if MOCK_API or SHEETY_ENDPOINT == 'mock':
        print('Simulating Sheety logging for exercises:')
        for exercise in exercise_data.get('exercises', []):
            print('- {name}: {duration} min, {cal} cal'.format(name=exercise.get('name'), duration=exercise.get('duration_min'), cal=exercise.get('nf_calories')))
    else:
        for exercise in exercise_data['exercises']:
            log_entry = {
                "sheet1": {
                    "date": today.strftime("%Y/%m/%d"),
                    "time": today.strftime("%H:%M:%S"),
                    "exercise": exercise['name'],
                    "duration": exercise['duration_min'],
                    "calories": exercise['nf_calories']
                }
            }

            auth = None
            if SHEETY_USER and SHEETY_PASS:
                auth = (SHEETY_USER, SHEETY_PASS)

            response = requests.post(
                url=SHEETY_ENDPOINT,
                json=log_entry,
                headers={'Content-Type': 'application/json'},
                auth=auth,
                timeout=15
            )