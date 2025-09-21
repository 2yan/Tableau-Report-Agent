import json
import requests
import os
from datetime import datetime
import pytz

def get_password():
    return os.getenv('AUTH_PASSWORD', 'YOUR_AUTH_PASSWORD')

def get_local_date():
    tz = pytz.timezone('America/New_York')  # Default to Eastern time, configurable
    local_time = datetime.now(tz)
    return local_time.date()
    

cache = {}


def check_data_once(text):
    today = get_local_date()
    text = f"""  Today is: {today.strftime('%A')} : {today}  Does the provided dataset pass the rules to check?
        Please provide your answer in Json. 
        """ + """
        { "extended_reason": "The extended reasoning over here", 
          "reason_summary" : " THE brief but specific reason summary (s) over here.",
          "pass": # THIS CAN BE True or False }
          
          """ + text

    global cache
    if 'gpt_key' not in cache.keys():
        # Get the API key from environment variable or config
        key = os.getenv('OPENAI_API_KEY', 'YOUR_OPENAI_API_KEY')
        cache['gpt_key'] = key
    
    key = cache['gpt_key']



    # Second part: Use the OpenAI API
    openai_url = "https://api.openai.com/v1/chat/completions"
    openai_headers = {
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json'
    }

    system_role = """
    You are a data valadation bot,
    you help validate if the provided data meets or fails the nuances of the rule. 
    """


    payload = {  "model": "gpt-4-0125-preview",
        "messages": [
          {
            "role": "system",
            "content": system_role
          },
          {
            "role": "user",
            "content": text
          }
        ], "response_format":{ "type": "json_object" }
      }

    response = requests.post(openai_url, headers=openai_headers, json=payload)
    response_json = response.json()
    ans = response_json['choices'][0]['message']['content']
    return json.loads(ans)



def check_data(text):
    try:
        results = []
    
        for i in range(3):
            result = check_data_once(text)
            results.append(result)
            
        pass_count = sum(result['pass'] for result in results)
        pass_majority = True if pass_count > 1 else False
        reason = next((result['reason_summary'] for result in results if result['pass'] == pass_majority), None)
        return {'pass': pass_majority, 'reason': reason}
        
    except Exception as e: 
        return {'pass': False, 'reason': 'Pausing subscription because ' + str(e)}