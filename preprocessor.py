# preprocessor.py
"""Data preprocessing and parsing for WhatsApp chat files - Enhanced iPhone Support"""

import re
import pandas as pd
import streamlit as st
from config import (
    MESSAGE_PATTERNS, DATETIME_FORMATS,
    SYSTEM_MESSAGE_PATTERNS
)


@st.cache_data(show_spinner=False)
def preprocess_chat(file_content):
    """
    Parse WhatsApp chat export with robust error handling
    Supports both Android and iPhone formats

    Args:
        file_content: Raw file content (bytes)

    Returns:
        tuple: (DataFrame, message) or (None, error_message)
    """
    try:
        # Decode file content
        try:
            text = file_content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                text = file_content.decode('utf-16')  # iPhone sometimes uses UTF-16
            except UnicodeDecodeError:
                text = file_content.decode('latin-1')

        lines = text.split('\n')

        # Enhanced regex patterns - covers Android, iPhone, and regional variations
        patterns = [
            # iPhone format: [1/15/24, 10:30:45 PM] Name: Message
            r'\[(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}:\d{2}\s*[AP]M)\]\s*([^:]+?):\s*(.*)',
            r'\[(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}:\d{2})\]\s*([^:]+?):\s*(.*)',

            # Android format: 1/15/24, 10:30 PM - Name: Message
            r'(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}\s*[AP]M)\s*-\s*([^:]+?):\s*(.*)',
            r'(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2})\s*-\s*([^:]+?):\s*(.*)',

            # With seconds (Android)
            r'(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}:\d{2}\s*[AP]M)\s*-\s*([^:]+?):\s*(.*)',
            r'(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}:\d{2})\s*-\s*([^:]+?):\s*(.*)',

            # Dash separator: 01-01-2024, 10:30 PM - Name: Message
            r'(\d{1,2}-\d{1,2}-\d{2,4}),?\s+(\d{1,2}:\d{2}\s*[AP]M)\s*-\s*([^:]+?):\s*(.*)',
            r'(\d{1,2}-\d{1,2}-\d{2,4}),?\s+(\d{1,2}:\d{2})\s*-\s*([^:]+?):\s*(.*)',
        ]

        messages = []
        current_message = None

        # Parse messages with multi-line support
        for line in lines:
            line = line.strip()
            if not line:
                continue

            matched = False
            for pattern in patterns:
                result = re.match(pattern, line)
                if result:
                    if current_message:
                        messages.append(current_message)
                    date, time, user, message = result.groups()
                    current_message = [date, time, user.strip(), message.strip()]
                    matched = True
                    break

            # Multi-line message continuation
            if not matched and current_message:
                current_message[3] += ' ' + line

        # Don't forget last message
        if current_message:
            messages.append(current_message)

        if not messages:
            return None, "No messages found. Please check the file format."

        # Create DataFrame
        df = pd.DataFrame(messages, columns=['Date', 'Time', 'User', 'Message'])

        # Mark system messages
        df['IsSystem'] = df['Message'].str.lower().apply(
            lambda x: any(pattern.lower() in str(x) for pattern in SYSTEM_MESSAGE_PATTERNS)
        )

        # Parse datetime with multiple format attempts - Enhanced for iPhone
        df['DateTime'] = pd.NaT  # Critical: Initialize as NaT (datetime type)

        # Extended datetime formats including iPhone variations
        datetime_formats = [
            # iPhone formats (with seconds, AM/PM)
            '%m/%d/%y %I:%M:%S %p',
            '%d/%m/%y %I:%M:%S %p',
            '%m/%d/%Y %I:%M:%S %p',
            '%d/%m/%Y %I:%M:%S %p',

            # iPhone formats (with seconds, 24-hour)
            '%m/%d/%y %H:%M:%S',
            '%d/%m/%y %H:%M:%S',
            '%m/%d/%Y %H:%M:%S',
            '%d/%m/%Y %H:%M:%S',

            # Android formats (no seconds)
            '%m/%d/%y %I:%M %p',
            '%d/%m/%y %I:%M %p',
            '%m/%d/%Y %I:%M %p',
            '%d/%m/%Y %I:%M %p',
            '%m/%d/%y %H:%M',
            '%d/%m/%y %H:%M',
            '%m/%d/%Y %H:%M',
            '%d/%m/%Y %H:%M',

            # Dash separator formats
            '%m-%d-%y %I:%M %p',
            '%d-%m-%y %I:%M %p',
            '%m-%d-%Y %I:%M %p',
            '%d-%m-%Y %I:%M %p',
            '%m-%d-%y %H:%M',
            '%d-%m-%y %H:%M',
        ]

        for fmt in datetime_formats:
            mask = pd.isna(df['DateTime'])
            if not mask.any():
                break
            try:
                parsed = pd.to_datetime(
                    df.loc[mask, 'Date'] + ' ' + df.loc[mask, 'Time'],
                    format=fmt,
                    errors='coerce'
                )
                df.loc[mask, 'DateTime'] = parsed
            except:
                continue

        # Filter out unparseable dates
        original_count = len(df)
        df = df[pd.notna(df['DateTime'])].copy()
        dropped_count = original_count - len(df)

        if len(df) == 0:
            return None, "Could not parse dates. Please ensure the file is a valid WhatsApp export."

        df = df.reset_index(drop=True)

        # Add time features
        df['Year'] = df['DateTime'].dt.year
        df['Month'] = df['DateTime'].dt.month
        df['Day'] = df['DateTime'].dt.day
        df['Hour'] = df['DateTime'].dt.hour
        df['DayName'] = df['DateTime'].dt.day_name()
        df['MonthName'] = df['DateTime'].dt.month_name()
        df['Date_Only'] = df['DateTime'].dt.date
        df['Word_Count'] = df['Message'].apply(lambda x: len(str(x).split()))
        df['Char_Count'] = df['Message'].apply(lambda x: len(str(x)))

        info_message = f"✅ Successfully parsed {len(df)} messages"
        if dropped_count > 0:
            info_message += f" ({dropped_count} system/invalid messages filtered)"

        return df, info_message

    except Exception as e:
        import traceback
        return None, f"Error parsing file: {str(e)}\n\nDetails:\n{traceback.format_exc()}"
