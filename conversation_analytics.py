# conversation_analytics.py
"""Advanced conversation-level analytics"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go


def detect_conversations(df, gap_hours=1):
    """
    Detect conversation threads based on time gaps
    
    Args:
        df: DataFrame with chat data
        gap_hours: Hours of inactivity to mark new conversation (default: 1)
    
    Returns:
        DataFrame with ConversationID added
    """
    df_user = df[~df['IsSystem']].copy().sort_values('DateTime')
    
    # Calculate time difference between messages
    df_user['TimeSinceLastMsg'] = df_user['DateTime'].diff().dt.total_seconds() / 3600
    
    # Mark new conversations (gap > threshold)
    df_user['IsNewConversation'] = df_user['TimeSinceLastMsg'] > gap_hours
    df_user['IsNewConversation'] = df_user['IsNewConversation'].fillna(True)
    
    # Assign conversation IDs
    df_user['ConversationID'] = df_user['IsNewConversation'].cumsum()
    
    return df_user


def conversation_statistics(df_conversations):
    """Calculate comprehensive conversation statistics"""
    
    # Group by conversation
    conv_stats = df_conversations.groupby('ConversationID').agg({
        'Message': 'count',
        'DateTime': ['min', 'max'],
        'User': 'nunique'
    }).reset_index()
    
    conv_stats.columns = ['ConversationID', 'MessageCount', 'StartTime', 'EndTime', 'UniqueUsers']
    
    # Calculate conversation duration in minutes
    conv_stats['Duration_Minutes'] = (
        (conv_stats['EndTime'] - conv_stats['StartTime']).dt.total_seconds() / 60
    )
    
    # Summary statistics
    summary = {
        'Total Conversations': len(conv_stats),
        'Avg Messages/Conversation': round(conv_stats['MessageCount'].mean(), 1),
        'Avg Duration (min)': round(conv_stats['Duration_Minutes'].mean(), 1),
        'Longest Conversation': int(conv_stats['MessageCount'].max()),
        'Shortest Conversation': int(conv_stats['MessageCount'].min()),
        'Avg Users/Conversation': round(conv_stats['UniqueUsers'].mean(), 1)
    }
    
    return summary, conv_stats


def conversation_starters_advanced(df_conversations):
    """
    Identify who starts conversations most often
    """
    # Get first message of each conversation
    starters = df_conversations.groupby('ConversationID').first()['User'].value_counts()
    
    return pd.DataFrame({
        'User': starters.index,
        'Conversations Started': starters.values,
        'Percentage': (starters.values / starters.sum() * 100).round(1)
    })


def detect_questions(df):
    """
    Detect questions in messages
    Returns DataFrame with question indicators
    """
    df_user = df[~df['IsSystem']].copy()
    
    # Question detection patterns
    question_patterns = [
        r'\?',  # Contains question mark
        r'^(what|when|where|who|why|how|which|whose)\b',  # Starts with question word
        r'\b(kya|kab|kahan|kaun|kaise|kyun)\b',  # Hinglish question words
    ]
    
    df_user['IsQuestion'] = df_user['Message'].str.lower().str.contains(
        '|'.join(question_patterns), regex=True, na=False
    )
    
    return df_user


def question_answer_analysis(df_questions):
    """
    Analyze question-answer patterns
    """
    total_questions = df_questions['IsQuestion'].sum()
    
    # Questions per user
    user_questions = df_questions[df_questions['IsQuestion']].groupby('User').size().sort_values(ascending=False)
    
    # Calculate response rate (messages following questions)
    df_questions = df_questions.sort_values('DateTime').copy()
    df_questions['PrevWasQuestion'] = df_questions['IsQuestion'].shift(1)
    df_questions['PrevUser'] = df_questions['User'].shift(1)
    
    # Responses to others' questions
    responses = df_questions[
        (df_questions['PrevWasQuestion'] == True) & 
        (df_questions['User'] != df_questions['PrevUser'])
    ]
    
    response_rate = len(responses) / total_questions * 100 if total_questions > 0 else 0
    
    # Who responds most to questions
    responders = responses['User'].value_counts().head(10)
    
    summary = {
        'Total Questions': int(total_questions),
        'Questions %': round(total_questions / len(df_questions) * 100, 1),
        'Response Rate': round(response_rate, 1),
        'Top Questioner': user_questions.index[0] if len(user_questions) > 0 else 'N/A',
        'Top Responder': responders.index[0] if len(responders) > 0 else 'N/A'
    }
    
    return summary, user_questions, responders


def conversation_length_distribution(conv_stats):
    """Create histogram of conversation lengths"""
    fig = px.histogram(
        conv_stats,
        x='MessageCount',
        nbins=30,
        title='Conversation Length Distribution',
        labels={'MessageCount': 'Messages per Conversation', 'count': 'Frequency'},
        color_discrete_sequence=['#4ECDC4']
    )
    fig.update_layout(showlegend=False)
    return fig


def conversation_duration_chart(conv_stats):
    """Create chart of conversation durations"""
    # Filter out very short conversations (< 1 min) for better visualization
    conv_filtered = conv_stats[conv_stats['Duration_Minutes'] >= 1]
    
    fig = px.box(
        conv_filtered,
        y='Duration_Minutes',
        title='Conversation Duration Distribution',
        labels={'Duration_Minutes': 'Duration (minutes)'},
        color_discrete_sequence=['#FF6B6B']
    )
    return fig


def conversation_timeline(df_conversations):
    """Show conversations over time"""
    conv_by_date = df_conversations.groupby([
        df_conversations['DateTime'].dt.date,
        'ConversationID'
    ]).size().reset_index(name='Messages')
    
    daily_conversations = conv_by_date.groupby(conv_by_date.columns[0]).size().reset_index(name='Conversations')
    daily_conversations.columns = ['Date', 'Conversations']
    
    fig = px.line(
        daily_conversations,
        x='Date',
        y='Conversations',
        title='Conversations Over Time',
        labels={'Date': 'Date', 'Conversations': 'Number of Conversations'},
        markers=True
    )
    fig.update_traces(line_color='#9B59B6', marker=dict(size=6))
    return fig


def inactive_periods(df):
    """Find longest inactive periods in chat"""
    df_sorted = df[~df['IsSystem']].sort_values('DateTime').copy()
    df_sorted['TimeSinceLastMsg'] = df_sorted['DateTime'].diff()
    
    # Get top 10 longest gaps
    longest_gaps = df_sorted.nlargest(10, 'TimeSinceLastMsg')[
        ['DateTime', 'TimeSinceLastMsg', 'User']
    ].copy()
    
    longest_gaps['Gap_Hours'] = longest_gaps['TimeSinceLastMsg'].dt.total_seconds() / 3600
    longest_gaps['Gap_Days'] = longest_gaps['Gap_Hours'] / 24
    
    return longest_gaps[['DateTime', 'Gap_Days', 'User']].round(1)
