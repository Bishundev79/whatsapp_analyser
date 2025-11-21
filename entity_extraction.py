# entity_extraction.py
"""Named Entity Recognition for WhatsApp chats"""

import pandas as pd
import spacy
import streamlit as st
from collections import Counter
import plotly.express as px


@st.cache_resource
def load_spacy_model():
    """Load spaCy model (cached)"""
    try:
        nlp = spacy.load("en_core_web_sm")
        return nlp
    except OSError:
        st.error("⚠️ spaCy model not found. Installing...")
        import subprocess
        subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
        nlp = spacy.load("en_core_web_sm")
        return nlp


@st.cache_data
def extract_entities(df, _nlp):
    """
    Extract named entities from messages
    
    Args:
        df: DataFrame with messages
        _nlp: spaCy model (use underscore to avoid caching warning)
    
    Returns:
        Dictionary of entity types and their frequencies
    """
    df_user = df[~df['IsSystem']].copy()
    
    # Combine all messages
    text = ' '.join(df_user['Message'].astype(str))
    
    # Process with spaCy (in batches for large texts)
    max_length = 1000000  # 1M chars at a time
    entities = []
    
    for i in range(0, len(text), max_length):
        chunk = text[i:i + max_length]
        doc = _nlp(chunk)
        entities.extend([(ent.text, ent.label_) for ent in doc.ents])
    
    # Count entities by type
    entity_dict = {}
    for text, label in entities:
        if label not in entity_dict:
            entity_dict[label] = []
        entity_dict[label].append(text)
    
    # Count frequencies
    entity_counts = {}
    for label, texts in entity_dict.items():
        entity_counts[label] = Counter(texts)
    
    return entity_counts


def entity_summary(entity_counts):
    """Create summary of extracted entities"""
    summary = {}
    
    # Entity type descriptions
    entity_descriptions = {
        'PERSON': 'People',
        'ORG': 'Organizations',
        'GPE': 'Places (Countries/Cities)',
        'DATE': 'Dates',
        'TIME': 'Times',
        'MONEY': 'Money/Prices',
        'PRODUCT': 'Products',
        'EVENT': 'Events',
        'LOC': 'Locations',
        'FAC': 'Facilities/Buildings'
    }
    
    for label, counter in entity_counts.items():
        if label in entity_descriptions:
            summary[entity_descriptions[label]] = len(counter)
    
    return summary


def top_entities_by_type(entity_counts, entity_type='PERSON', top_n=10):
    """Get top N entities of a specific type"""
    if entity_type not in entity_counts:
        return pd.DataFrame(columns=['Entity', 'Count'])
    
    top_entities = entity_counts[entity_type].most_common(top_n)
    
    return pd.DataFrame(top_entities, columns=['Entity', 'Count'])


def entity_type_distribution(entity_counts):
    """Create pie chart of entity type distribution"""
    # Count total entities per type
    type_counts = {label: sum(counter.values()) for label, counter in entity_counts.items()}
    
    # Filter to interesting types only
    interesting_types = ['PERSON', 'ORG', 'GPE', 'DATE', 'MONEY', 'PRODUCT', 'EVENT']
    filtered_counts = {k: v for k, v in type_counts.items() if k in interesting_types}
    
    if not filtered_counts:
        return None
    
    fig = px.pie(
        names=list(filtered_counts.keys()),
        values=list(filtered_counts.values()),
        title='Named Entity Distribution',
        hole=0.3
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig


def entity_timeline(df, entity_counts, entity_type='PERSON'):
    """Show when specific entities are mentioned over time"""
    if entity_type not in entity_counts:
        return None
    
    df_user = df[~df['IsSystem']].copy()
    
    # Get top entities
    top_entities = [ent for ent, count in entity_counts[entity_type].most_common(5)]
    
    # Find mentions over time
    timeline_data = []
    
    for entity in top_entities:
        # Find messages containing this entity
        mentions = df_user[df_user['Message'].str.contains(entity, case=False, na=False)]
        
        # Group by date
        daily_mentions = mentions.groupby(mentions['DateTime'].dt.date).size()
        
        for date, count in daily_mentions.items():
            timeline_data.append({
                'Date': date,
                'Entity': entity,
                'Mentions': count
            })
    
    if not timeline_data:
        return None
    
    timeline_df = pd.DataFrame(timeline_data)
    
    fig = px.line(
        timeline_df,
        x='Date',
        y='Mentions',
        color='Entity',
        title=f'Entity Mentions Over Time ({entity_type})',
        markers=True
    )
    return fig


def entity_by_user(df, entity_counts, entity_type='PERSON'):
    """Show which users mention specific entities most"""
    if entity_type not in entity_counts:
        return None
    
    df_user = df[~df['IsSystem']].copy()
    
    # Get top entities
    top_entities = [ent for ent, count in entity_counts[entity_type].most_common(5)]
    
    user_entity_data = []
    
    for entity in top_entities:
        # Find who mentions this entity
        mentions = df_user[df_user['Message'].str.contains(entity, case=False, na=False)]
        user_counts = mentions['User'].value_counts()
        
        for user, count in user_counts.items():
            user_entity_data.append({
                'User': user,
                'Entity': entity,
                'Mentions': count
            })
    
    if not user_entity_data:
        return None
    
    user_entity_df = pd.DataFrame(user_entity_data)
    
    fig = px.bar(
        user_entity_df,
        x='Entity',
        y='Mentions',
        color='User',
        title=f'Entity Mentions by User ({entity_type})',
        barmode='group'
    )
    return fig


def extract_locations(entity_counts):
    """Extract and list all location entities (GPE, LOC, FAC)"""
    locations = []
    
    for entity_type in ['GPE', 'LOC', 'FAC']:
        if entity_type in entity_counts:
            for location, count in entity_counts[entity_type].most_common(20):
                locations.append({
                    'Location': location,
                    'Type': entity_type,
                    'Mentions': count
                })
    
    if not locations:
        return None
    
    return pd.DataFrame(locations).sort_values('Mentions', ascending=False)


def extract_people(entity_counts):
    """Extract and list all people mentioned"""
    if 'PERSON' not in entity_counts:
        return None
    
    people = []
    for person, count in entity_counts['PERSON'].most_common(30):
        people.append({
            'Person': person,
            'Mentions': count
        })
    
    return pd.DataFrame(people)


def extract_organizations(entity_counts):
    """Extract and list all organizations mentioned"""
    if 'ORG' not in entity_counts:
        return None
    
    orgs = []
    for org, count in entity_counts['ORG'].most_common(20):
        orgs.append({
            'Organization': org,
            'Mentions': count
        })
    
    return pd.DataFrame(orgs)
