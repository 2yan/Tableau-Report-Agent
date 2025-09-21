



# Tableau Report Checker Lambda Function

import json
import tab_tools
import checker
import requests
import emailer
from datetime import datetime
import pandas as pd
import pytz
import json
import os
import base64

def get_today():
    utc_now = pd.Timestamp.utcnow() 
    return utc_now.tz_convert('America/New_York')
    
    
    
def get_rules(event):
    print(event)
    # Raw Event has been passed in
    if 'workbook_name' in event.keys():
        return event
    
    passcode = event.get('headers', {}).get('authorization', '')
    expected_token = os.getenv('AUTH_TOKEN', 'YOUR_AUTH_TOKEN')
    if passcode != expected_token:
        raise ValueError('NOT AUTHORIZED')

    if 'queryStringParameters' in event.keys():
        return event['queryStringParameters']

    if 'body' in event.keys():
        if not event['body']:
            raise KeyError('No Params Passed in')
        body = event['body']
        if event.get('isBase64Encoded', False):
            body = base64.b64decode(body).decode('utf-8')
        return json.loads(body)
    raise ValueError("Please check the rules in " + str(event))


def do_full_rule_flow(rule, today):
        
    # Mock date data for generic implementation
    date_data = pd.DataFrame([{
        'date': today.strftime("%Y-%m-%d"),
        'special_tag': 'Regular Day',
        'propensity': 1.0
    }])
    
    date_data = date_data.iloc[0].to_dict()
    holiday = date_data['SPECIAL_TAG']
        
    try:
        datas = tab_tools.get_data(rule['workbook_name'], rule['server_url'])
    except Exception as e:
        datas = '<NO DATA! PLEASE FAIL THIS CHECK>'
    ai_query = f"""
    Raw Data
    
    - {','.join(str(x) for x in datas)} 
    
    Supporting Information: 
    - Today's Date: {today.strftime('%Y-%m-%d')}
    - Day of the Week: {today.strftime('%A')}
    - Special Day/ Holiday: {holiday}
    
    Rules to Check:
     - {rule['instructions']}
    """
    ans = checker.check_data(ai_query)

    print(f"""
    DATA
    {datas}
    Rule:
    {rule['instructions']}
    
    RESULT:
    {str(ans)}
    
    """)
    

    if ans['pass']:
        ''
        tab_tools.manage_schedule(rule['schedule'],rule['server_url'] ,'resume')
    else:
        ''
        tab_tools.manage_schedule(rule['schedule'],rule['server_url'] ,'pause')
    return ans, datas
    
def get_local_date():
    tz = pytz.timezone('America/New_York')
    local_time = datetime.now(tz)
    return local_time.date()
    


    
def lambda_handler(event, context):
    # CHECKS THE RULES
    try:
        rule = get_rules(event)
    except Exception as e: 
        emailer.text_all("Alert: CONFIG ERROR - MALFORMED RULES:" + str(e))
        return {
        'statusCode': 418,
        'body': str(e)
            }
        
    for thing in ['server_url', 'schedule', 'workbook_name', 'instructions', 'recipients']: 
        if thing not in rule.keys():
            emailer.text_all(f'Alert: {thing} is missing from Rules')
            return { 'statusCode': 418,
            'body': f'{thing} is missing from rules'
            }
    try: 
        today  = get_today()
        result, data = do_full_rule_flow(rule, today)
    except Exception as e: 
        emailer.text_all('Alert: CONFIG ERROR - Failed to check report due to the following error')
        emailer.text_all(str(e))
        return {
        'statusCode': 418,
        'body': str(e)
            }

    fail = not(result['pass'])
    recipients = rule['recipients']
    
    success_msg = rule.get('success_msg')
    
    should_send = bool(success_msg)
    
    if fail: 
        should_send = True

    print(f'SHOULD SEND IS : {should_send}')
    print(f'success_msg param is {success_msg}')
    print(f'fail is {fail}')
    
    
    if should_send:
        if fail:
            text = f"""
            Alert: The Schedule 
            {rule['schedule']}
            has been paused because: 
            {result['reason']}
            """
        else:
            text = f"""
            Success: The Schedule 
            {rule['schedule']}
            has been RESUMED:
            {result['reason']}
            """
            print(text)
            

        if recipients == 'ALL':
            emailer.text_all(text)
        else:
            if isinstance(recipients, str):
                recipients = [recipients]
            for recipient in recipients:
                emailer.send_email(rule['schedule'], text, recipient)
    else:
        text = "PASSED "
    return {
        'statusCode': 200,
        'body': text
    }