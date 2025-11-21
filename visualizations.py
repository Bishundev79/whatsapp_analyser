# visualizations.py
"""Visualization functions for WhatsApp chat data"""

import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx
import streamlit as st
from wordcloud import WordCloud
from config import HINGLISH_STOPWORDS, MEDIA_PATTERNS


def generate_wordcloud_fig(df):
    """Generate word cloud with Hinglish stopwords"""
    df_user = df[~df['IsSystem']]
    text_messages = df_user[~df_user['Message'].str.contains(
        MEDIA_PATTERNS, case=False, na=False
    )]

    text = ' '.join(text_messages['Message'].astype(str))
    if len(text) < 50:
        return None

    try:
        wc = WordCloud(
            width=1200, height=600, background_color='white', colormap='viridis',
            stopwords=HINGLISH_STOPWORDS, max_words=100,
            relative_scaling=0.5, min_font_size=10
        ).generate(text)

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.imshow(wc, interpolation='bilinear')
        ax.axis('off')
        plt.tight_layout(pad=0)
        return fig
    except Exception as e:
        st.error(f"Error generating word cloud: {str(e)}")
        return None


def activity_timeline(df):
    """Create interactive daily activity timeline"""
    df_user = df[~df['IsSystem']]
    daily_timeline = df_user.groupby('Date_Only').size().reset_index(name='Messages')

    fig = px.area(
        daily_timeline, x='Date_Only', y='Messages',
        labels={'Date_Only': 'Date', 'Messages': 'Number of Messages'},
        title='Daily Activity Timeline'
    )
    fig.update_traces(line_color='#00D9FF', fillcolor='rgba(0, 217, 255, 0.3)')
    fig.update_layout(hovermode='x unified')
    return fig


def weekly_activity_heatmap(df):
    """Create comprehensive weekly activity heatmap"""
    df_user = df[~df['IsSystem']]
    ordered_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    heatmap_data = df_user.pivot_table(
        index='DayName', columns='Hour', values='Message', aggfunc='count'
    ).fillna(0)
    heatmap_data = heatmap_data.reindex(ordered_days)

    fig = px.imshow(
        heatmap_data,
        labels=dict(x="Hour of Day", y="Day of Week", color="Messages"),
        x=[f"{h:02d}:00" for h in heatmap_data.columns],
        y=heatmap_data.index,
        color_continuous_scale='YlOrRd',
        title='Weekly Activity Heatmap',
        aspect='auto'
    )
    fig.update_layout(height=400)
    return fig


def monthly_activity(df):
    """Create monthly activity visualization"""
    df_user = df[~df['IsSystem']]
    monthly_data = df_user.groupby('MonthName').size()

    month_order = ['January', 'February', 'March', 'April', 'May', 'June',
                   'July', 'August', 'September', 'October', 'November', 'December']
    monthly_data = monthly_data.reindex([m for m in month_order if m in monthly_data.index])

    fig = px.bar(
        x=monthly_data.index, y=monthly_data.values,
        labels={'x': 'Month', 'y': 'Number of Messages'},
        title='Monthly Activity Distribution'
    )
    fig.update_traces(marker_color='#FF6B6B')
    return fig


def hourly_activity(df):
    """Create hourly activity distribution"""
    df_user = df[~df['IsSystem']]
    hourly_data = df_user.groupby('Hour').size().reset_index(name='Messages')

    fig = px.line(
        hourly_data, x='Hour', y='Messages',
        labels={'Hour': 'Hour of Day', 'Messages': 'Number of Messages'},
        title='Hourly Activity Distribution',
        markers=True
    )
    fig.update_traces(line_color='#4ECDC4', marker=dict(size=8))
    # FIX: Changed update_xaxis to update_xaxes (correct Plotly method)
    fig.update_xaxes(tickmode='linear', tick0=0, dtick=2)
    return fig


def interaction_network(df):
    """Create advanced user interaction network"""
    df_user = df[~df['IsSystem']].sort_values('DateTime').copy()
    df_user['PrevUser'] = df_user['User'].shift(1)

    edges = df_user[df_user['User'] != df_user['PrevUser']][['PrevUser', 'User']]
    edge_counts = edges.groupby(['PrevUser', 'User']).size().reset_index(name='Weight')

    if len(edge_counts) == 0:
        return None

    G = nx.DiGraph()
    for _, row in edge_counts.iterrows():
        if pd.notna(row['PrevUser']) and pd.notna(row['User']):
            G.add_edge(row['PrevUser'], row['User'], weight=row['Weight'])

    if len(G.nodes()) == 0:
        return None

    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # Create edges
    edge_x, edge_y = [], []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.5, color='#888'),
        hoverinfo='none', mode='lines', opacity=0.5
    )

    # Create nodes
    node_x, node_y, node_text, node_size, node_color, node_labels = [], [], [], [], [], []
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)

        out_degree = G.out_degree(node)
        in_degree = G.in_degree(node)

        node_labels.append(node)
        node_text.append(
            f"<b>{node}</b><br>Messages initiated: {out_degree}<br>Responses received: {in_degree}"
        )
        node_size.append(15 + 3 * out_degree)
        node_color.append(out_degree)

    node_trace = go.Scatter(
        x=node_x, y=node_y, mode='markers+text', text=node_labels,
        textposition="top center", textfont=dict(size=10, color='black'),
        hovertext=node_text, hoverinfo='text',
        marker=dict(
            showscale=True, colorscale='Viridis', size=node_size, color=node_color,
            colorbar=dict(
                thickness=15,
                title=dict(text='Messages<br>Initiated', side='right'),
                xanchor='left'
            ),
            line=dict(width=2, color='white')
        )
    )

    fig = go.Figure(
        data=[edge_trace, node_trace],
        layout=go.Layout(
            title='User Interaction Network<br><sub>Who responds to whom?</sub>',
            showlegend=False, hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=60),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=600
        )
    )
    return fig