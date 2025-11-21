# sentiment.py
"""Sentiment analysis for WhatsApp messages - FIXED"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import streamlit as st


@st.cache_data
def analyze_sentiment(df):
    """
    Analyze sentiment of messages using VADER

    Returns:
        DataFrame with sentiment scores added
    """
    analyzer = SentimentIntensityAnalyzer()

    df_user = df[~df['IsSystem']].copy()

    # Calculate sentiment for each message
    def get_sentiment(text):
        try:
            scores = analyzer.polarity_scores(str(text))
            return scores['compound']
        except:
            return 0.0

    df_user['Sentiment'] = df_user['Message'].apply(get_sentiment)

    # Classify sentiment
    def classify_sentiment(score):
        if score >= 0.05:
            return 'Positive'
        elif score <= -0.05:
            return 'Negative'
        else:
            return 'Neutral'

    df_user['Sentiment_Category'] = df_user['Sentiment'].apply(classify_sentiment)

    return df_user


def sentiment_summary_stats(df_sentiment):
    """Calculate sentiment summary statistics"""
    total = len(df_sentiment)
    positive = len(df_sentiment[df_sentiment['Sentiment_Category'] == 'Positive'])
    negative = len(df_sentiment[df_sentiment['Sentiment_Category'] == 'Negative'])
    neutral = len(df_sentiment[df_sentiment['Sentiment_Category'] == 'Neutral'])
    avg_sentiment = df_sentiment['Sentiment'].mean()

    return {
        'Total Messages': total,
        'Positive': positive,
        'Negative': negative,
        'Neutral': neutral,
        'Positive %': round((positive / total) * 100, 1),
        'Negative %': round((negative / total) * 100, 1),
        'Neutral %': round((neutral / total) * 100, 1),
        'Avg Sentiment': round(avg_sentiment, 3)
    }


def sentiment_over_time(df_sentiment):
    """Create sentiment trend over time"""
    daily_sentiment = df_sentiment.groupby('Date_Only').agg({
        'Sentiment': 'mean'
    }).reset_index()

    fig = px.line(
        daily_sentiment,
        x='Date_Only',
        y='Sentiment',
        title='Sentiment Trend Over Time',
        labels={'Date_Only': 'Date', 'Sentiment': 'Average Sentiment Score'}
    )
    fig.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Neutral")
    fig.update_traces(line_color='#00D9FF', line_width=2)
    fig.update_layout(hovermode='x unified')
    return fig


def sentiment_distribution(df_sentiment):
    """Create sentiment distribution pie chart"""
    sentiment_counts = df_sentiment['Sentiment_Category'].value_counts()

    colors = {'Positive': '#4CAF50', 'Negative': '#F44336', 'Neutral': '#FFC107'}

    fig = px.pie(
        values=sentiment_counts.values,
        names=sentiment_counts.index,
        title='Sentiment Distribution',
        color=sentiment_counts.index,
        color_discrete_map=colors
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig


def user_sentiment_comparison(df_sentiment):
    """Compare sentiment across users - FIXED for single user"""
    user_sentiment = df_sentiment.groupby('User').agg({
        'Sentiment': 'mean'
    }).sort_values('Sentiment', ascending=False).head(10)

    # FIXED: Convert to DataFrame format for px.bar
    user_sentiment_df = user_sentiment.reset_index()
    user_sentiment_df.columns = ['User', 'Avg_Sentiment']

    fig = px.bar(
        user_sentiment_df,
        x='User',
        y='Avg_Sentiment',
        title='Average Sentiment by User',
        labels={'User': 'User', 'Avg_Sentiment': 'Average Sentiment Score'},
        color='Avg_Sentiment',
        color_continuous_scale='RdYlGn'
    )
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    return fig


def sentiment_heatmap(df_sentiment):
    """Create sentiment heatmap by day and hour"""
    ordered_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    heatmap_data = df_sentiment.pivot_table(
        index='DayName',
        columns='Hour',
        values='Sentiment',
        aggfunc='mean'
    ).fillna(0)

    heatmap_data = heatmap_data.reindex(ordered_days)

    fig = px.imshow(
        heatmap_data,
        labels=dict(x="Hour of Day", y="Day of Week", color="Avg Sentiment"),
        x=[f"{h:02d}:00" for h in heatmap_data.columns],
        y=heatmap_data.index,
        color_continuous_scale='RdYlGn',
        title='Sentiment Heatmap - Day vs Hour',
        aspect='auto'
    )
    fig.update_layout(height=400)
    return fig


def most_positive_negative_messages(df_sentiment, n=5):
    """Get most positive and negative messages"""
    most_positive = df_sentiment.nlargest(n, 'Sentiment')[['User', 'Message', 'Sentiment', 'DateTime']]
    most_negative = df_sentiment.nsmallest(n, 'Sentiment')[['User', 'Message', 'Sentiment', 'DateTime']]

    return most_positive, most_negative
