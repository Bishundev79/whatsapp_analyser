# analytics.py
"""Analytics and statistical functions for WhatsApp chat data"""

import re
import pandas as pd
from collections import Counter
from config import URL_PATTERN, MEDIA_PATTERNS, EMOJI_PATTERN


def basic_stats(df):
    """Calculate comprehensive chat statistics"""
    df_user = df[~df['IsSystem']]
    
    # Media count
    media_count = df_user[df_user['Message'].str.contains(
        MEDIA_PATTERNS, case=False, na=False
    )].shape[0]
    
    # URL extraction
    urls = []
    for msg in df_user['Message']:
        urls.extend(re.findall(URL_PATTERN, str(msg)))
    
    # Total words (excluding media messages)
    text_messages = df_user[~df_user['Message'].str.contains(
        MEDIA_PATTERNS, case=False, na=False
    )]
    total_words = int(text_messages['Word_Count'].sum())
    
    # Date range
    date_range = f"{df['DateTime'].min().strftime('%Y-%m-%d')} to {df['DateTime'].max().strftime('%Y-%m-%d')}"
    
    # Average response time
    df_sorted = df_user.sort_values('DateTime')
    df_sorted['TimeDiff'] = df_sorted['DateTime'].diff().dt.total_seconds() / 60
    avg_response_time = df_sorted['TimeDiff'].median()
    
    return {
        "Total Messages": len(df_user),
        "Total Words": total_words,
        "Media Shared": media_count,
        "URLs Shared": len(urls),
        "Unique Users": df_user['User'].nunique(),
        "Date Range": date_range,
        "Avg Response Time (min)": round(avg_response_time, 1) if not pd.isna(avg_response_time) else "N/A"
    }


def user_stats(df):
    """Get detailed per-user statistics"""
    df_user = df[~df['IsSystem']]
    
    user_msg_count = df_user['User'].value_counts().head(10)
    user_avg_words = df_user.groupby('User')['Word_Count'].mean().sort_values(ascending=False).head(10)
    
    media_mask = df_user['Message'].str.contains(MEDIA_PATTERNS, case=False, na=False)
    user_media = df_user[media_mask]['User'].value_counts().head(10)
    user_activity_hour = df_user.groupby(['User', 'Hour']).size()
    
    return user_msg_count, user_avg_words, user_media, user_activity_hour


def emoji_analysis(df):
    """Comprehensive emoji usage analysis"""
    df_user = df[~df['IsSystem']]
    emoji_pattern = re.compile(EMOJI_PATTERN, flags=re.UNICODE)
    
    emojis = []
    emoji_users = []
    
    for idx, row in df_user.iterrows():
        found_emojis = emoji_pattern.findall(str(row['Message']))
        emojis.extend(found_emojis)
        emoji_users.extend([row['User']] * len(found_emojis))
    
    if not emojis:
        return None, None
    
    emoji_counts = Counter(emojis).most_common(15)
    emoji_df = pd.DataFrame(emoji_counts, columns=['Emoji', 'Count'])
    
    emoji_user_counts = Counter(emoji_users).most_common(10)
    emoji_user_df = pd.DataFrame(emoji_user_counts, columns=['User', 'Emoji Count'])
    
    return emoji_df, emoji_user_df


def most_active_days(df):
    """Find most active days"""
    df_user = df[~df['IsSystem']]
    daily_activity = df_user.groupby('Date_Only').size().sort_values(ascending=False).head(10)
    return pd.DataFrame({'Date': daily_activity.index.astype(str), 'Messages': daily_activity.values})


def response_time_analysis(df):
    """Analyze response times between users"""
    df_user = df[~df['IsSystem']].sort_values('DateTime').copy()
    df_user['PrevUser'] = df_user['User'].shift(1)
    df_user['PrevTime'] = df_user['DateTime'].shift(1)
    df_user['ResponseTime'] = (df_user['DateTime'] - df_user['PrevTime']).dt.total_seconds() / 60
    
    responses = df_user[df_user['User'] != df_user['PrevUser']].copy()
    responses = responses[responses['ResponseTime'] < 1440]  # Filter > 1 day
    
    if len(responses) == 0:
        return None
    
    return responses.groupby('User')['ResponseTime'].median().sort_values().head(10)


def conversation_starters(df):
    """Identify who starts conversations most often"""
    df_user = df[~df['IsSystem']].sort_values('DateTime').copy()
    df_user['TimeSinceLastMsg'] = df_user['DateTime'].diff().dt.total_seconds() / 3600
    df_user['IsStarter'] = df_user['TimeSinceLastMsg'] > 1  # > 1 hour gap = new conversation
    
    starters = df_user[df_user['IsStarter']]['User'].value_counts().head(10)
    return pd.DataFrame({'User': starters.index, 'Conversations Started': starters.values})
