#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Nov  7 16:40:39 2023

@author: ryan
"""
import json
import boto3

   
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
import os

numbers = {
    "analyst1": {
        "phone": "YOUR_PHONE_1",
        "carrier": "Verizon",
        "gateway": "YOUR_PHONE_1@vtext.com"
    },
    "analyst2": {
        "phone": "YOUR_PHONE_2",
        "carrier": "AT&T",
        "gateway": "YOUR_PHONE_2@txt.att.net"
    },
    "manager1": {
        "phone": "YOUR_PHONE_3",
        "carrier": "T-Mobile",
        "gateway": "YOUR_PHONE_3@msg.fi.google.com"
    }
}

def get_email_pass():
    # Return email password from environment variable
    return os.getenv('EMAIL_PASSWORD', 'YOUR_EMAIL_PASSWORD')




def make_cool(text):

    # Get OpenAI API key from environment variable
    key = os.getenv('OPENAI_API_KEY', 'YOUR_OPENAI_API_KEY')

    # Second part: Use the OpenAI API
    openai_url = "https://api.openai.com/v1/chat/completions"
    openai_headers = {
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json'
    }

    system_role = """
    You are a professional data analyst assistant. You provide clear, concise summaries with a touch of personality. 
    Keep your responses brief and informative, and occasionally add a light, professional comment when appropriate.
    """

    payload = {  "model": "gpt-3.5-turbo",
        "messages": [
          {
            "role": "system",
            "content": system_role
          },
          {
            "role": "user",
            "content": text
          }
        ]
      }

    response = requests.post(openai_url, headers=openai_headers, json=payload)
    response_json = response.json()
    ans = response_json['choices'][0]['message']['content']
    return ans
    
    
    
email_password = False

def send_email(subject, message, to):
    global email_password
    if not email_password: 
        email_password = get_email_pass()
        
    s = smtplib.SMTP('smtp.office365.com', 587)
    s.ehlo()
    s.starttls()
    s.login(os.getenv('EMAIL_USER', 'reporting@yourcompany.com'), email_password)
    
    # Create the message
    msg = MIMEMultipart()
    msg['From'] = os.getenv('EMAIL_USER', 'reporting@yourcompany.com')
    msg['To'] = to
    msg['Subject'] = subject
    msg.attach(MIMEText(message, 'plain'))

    # Send the email
    print('Sending Message : ')
    print(f"""
    Subject: {subject}
    recipient: {to}
    Message: {message}
    """)

    try:
        s.send_message(msg)
    except Exception as e:
        raise ValueError(f'Failed to Email: {to}, if this is a phone number please include gateway for example 1231230123@txt.att.net')
    s.quit()
    
def text_all(message):
        
    client = boto3.client('sns')
    response = client.publish(TopicArn=os.getenv('SNS_TOPIC_ARN', 'YOUR_SNS_TOPIC_ARN'),Message= message)

