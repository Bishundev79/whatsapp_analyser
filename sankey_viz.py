# sankey_viz.py
"""Sankey diagram for message flow visualization"""

import pandas as pd
import plotly.graph_objects as go


def create_sankey_diagram(df, top_n=10):
    """
    Create Sankey diagram showing message flow between users
    
    Args:
        df: DataFrame with chat data
        top_n: Number of top users to include
    
    Returns:
        Plotly figure object
    """
    df_user = df[~df['IsSystem']].copy().sort_values('DateTime')
    
    # Get top N users by message count
    top_users = df_user['User'].value_counts().head(top_n).index.tolist()
    df_filtered = df_user[df_user['User'].isin(top_users)].copy()
    
    # Create sender-receiver pairs
    df_filtered['NextUser'] = df_filtered['User'].shift(-1)
    df_filtered = df_filtered[df_filtered['User'] != df_filtered['NextUser']]
    
    # Count interactions
    interactions = df_filtered.groupby(['User', 'NextUser']).size().reset_index(name='Count')
    
    # Filter out small interactions for clarity
    min_interactions = interactions['Count'].quantile(0.1)  # Bottom 10% threshold
    interactions = interactions[interactions['Count'] >= min_interactions]
    
    if len(interactions) == 0:
        return None
    
    # Create node list
    users = list(set(interactions['User'].tolist() + interactions['NextUser'].tolist()))
    user_to_idx = {user: idx for idx, user in enumerate(users)}
    
    # Prepare data for Sankey
    source = [user_to_idx[user] for user in interactions['User']]
    target = [user_to_idx[user] for user in interactions['NextUser']]
    value = interactions['Count'].tolist()
    
    # Color palette
    colors = [
        'rgba(31, 119, 180, 0.8)',
        'rgba(255, 127, 14, 0.8)',
        'rgba(44, 160, 44, 0.8)',
        'rgba(214, 39, 40, 0.8)',
        'rgba(148, 103, 189, 0.8)',
        'rgba(140, 86, 75, 0.8)',
        'rgba(227, 119, 194, 0.8)',
        'rgba(127, 127, 127, 0.8)',
        'rgba(188, 189, 34, 0.8)',
        'rgba(23, 190, 207, 0.8)',
    ]
    
    node_colors = [colors[i % len(colors)] for i in range(len(users))]
    
    # Create Sankey diagram
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="white", width=2),
            label=users,
            color=node_colors
        ),
        link=dict(
            source=source,
            target=target,
            value=value,
            color='rgba(200, 200, 200, 0.4)'
        )
    )])
    
    fig.update_layout(
        title="Message Flow Between Users<br><sub>Shows who typically responds to whom</sub>",
        font=dict(size=12),
        height=600,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    return fig


def create_simplified_sankey(df):
    """
    Create simpler Sankey for 2-3 users
    Shows clearer flow patterns for small groups
    """
    df_user = df[~df['IsSystem']].copy().sort_values('DateTime')
    
    # Get all users
    users = df_user['User'].unique().tolist()
    
    if len(users) > 5:
        # Use regular sankey for larger groups
        return create_sankey_diagram(df)
    
    # Create sender-receiver pairs
    df_user['NextUser'] = df_user['User'].shift(-1)
    interactions = df_user[df_user['User'] != df_user['NextUser']].groupby(
        ['User', 'NextUser']
    ).size().reset_index(name='Count')
    
    if len(interactions) == 0:
        return None
    
    # Create node mapping
    user_to_idx = {user: idx for idx, user in enumerate(users)}
    
    source = [user_to_idx[user] for user in interactions['User']]
    target = [user_to_idx[user] for user in interactions['NextUser']]
    value = interactions['Count'].tolist()
    
    # Colors
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8']
    node_colors = [colors[i % len(colors)] for i in range(len(users))]
    
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=20,
            thickness=30,
            line=dict(color="white", width=3),
            label=users,
            color=node_colors
        ),
        link=dict(
            source=source,
            target=target,
            value=value,
            color='rgba(150, 150, 150, 0.3)'
        )
    )])
    
    fig.update_layout(
        title="Conversation Flow<br><sub>Who messages after whom</sub>",
        font=dict(size=14),
        height=500,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    return fig


def message_flow_stats(df):
    """
    Calculate message flow statistics
    """
    df_user = df[~df['IsSystem']].copy().sort_values('DateTime')
    df_user['NextUser'] = df_user['User'].shift(-1)
    
    # Interactions
    interactions = df_user[df_user['User'] != df_user['NextUser']]
    
    # Most common flows
    flows = interactions.groupby(['User', 'NextUser']).size().sort_values(ascending=False).head(10)
    
    flow_data = []
    for (sender, receiver), count in flows.items():
        flow_data.append({
            'From': sender,
            'To': receiver,
            'Messages': count
        })
    
    return pd.DataFrame(flow_data)


def create_chord_diagram_data(df):
    """
    Prepare data for chord diagram (can be used with external libraries)
    Returns interaction matrix
    """
    df_user = df[~df['IsSystem']].copy().sort_values('DateTime')
    df_user['NextUser'] = df_user['User'].shift(-1)
    
    # Get interactions
    interactions = df_user[df_user['User'] != df_user['NextUser']].groupby(
        ['User', 'NextUser']
    ).size().reset_index(name='Count')
    
    # Create matrix
    users = sorted(df_user['User'].unique())
    matrix = pd.DataFrame(0, index=users, columns=users)
    
    for _, row in interactions.iterrows():
        matrix.loc[row['User'], row['NextUser']] = row['Count']
    
    return matrix
