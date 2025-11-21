# app.py
"""Main Streamlit application for WhatsApp Chat Analyzer - Phase 1 Enhanced"""

import streamlit as st
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt

# Import custom modules
from preprocessor import preprocess_chat
from analytics import (
    basic_stats, user_stats, emoji_analysis,
    most_active_days, response_time_analysis, conversation_starters
)
from visualizations import (
    generate_wordcloud_fig, activity_timeline, weekly_activity_heatmap,
    monthly_activity, hourly_activity, interaction_network
)
# NEW: Import sentiment analysis and PDF export
from sentiment import (
    analyze_sentiment, sentiment_summary_stats, sentiment_over_time,
    sentiment_distribution, user_sentiment_comparison, sentiment_heatmap,
    most_positive_negative_messages
)
from pdf_export import generate_pdf_report

# NEW Phase 2 imports:
from conversation_analytics import (
    detect_conversations, conversation_statistics,
    conversation_starters_advanced, detect_questions,
    question_answer_analysis, conversation_length_distribution,
    conversation_duration_chart, conversation_timeline, inactive_periods
)
from entity_extraction import (
    load_spacy_model, extract_entities, entity_summary,
    top_entities_by_type, entity_type_distribution,
    extract_people, extract_locations, extract_organizations
)
from sankey_viz import (
    create_sankey_diagram, create_simplified_sankey, message_flow_stats
)

from ai_insights import render_ai_insights_tab
# Configure page
st.set_page_config(
    page_title="WhatsApp Chat Analyzer Pro",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - FIXED for dark mode visibility
st.markdown("""
    <style>
    .main { padding: 1rem; }

    /* Fix metric card visibility in both light and dark mode */
    .stMetric {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }

    /* Force metric labels to be visible in dark mode */
    [data-testid="stMetricLabel"] {
        color: #262730 !important;
    }

    /* Force metric values to be visible in dark mode */
    [data-testid="stMetricValue"] {
        color: #0e1117 !important;
        font-weight: 600 !important;
    }

    /* Dark mode specific fixes */
    @media (prefers-color-scheme: dark) {
        .stMetric {
            background-color: #262730;
        }

        [data-testid="stMetricLabel"] {
            color: #fafafa !important;
        }

        [data-testid="stMetricValue"] {
            color: #ffffff !important;
        }
    }

    /* Also handle manual dark theme toggle */
    [data-theme="dark"] .stMetric {
        background-color: #262730;
    }

    [data-theme="dark"] [data-testid="stMetricLabel"] {
        color: #fafafa !important;
    }

    [data-theme="dark"] [data-testid="stMetricValue"] {
        color: #ffffff !important;
    }
    </style>
""", unsafe_allow_html=True)


def main():
    st.title("💬 WhatsApp Chat Analyzer Pro")
    st.markdown("**Advanced analytics for WhatsApp conversations** - Hinglish supported! 🚀")

    # Sidebar - File Upload
    with st.sidebar:
        st.header("📁 Upload Chat File")
        uploaded_file = st.file_uploader(
            "Choose a WhatsApp chat export (.txt)",
            type=['txt']
        )

        st.markdown("---")
        with st.expander("📖 How to Export", expanded=False):
            st.markdown("""
            **iOS:** Chat → Contact name → Export Chat → Without Media

            **Android:** Chat → ⋮ → More → Export Chat → Without Media
            """)

        st.markdown("---")
        st.markdown("### 🌐 Hinglish + English")
        st.caption("✅ Comprehensive stopword filtering")

        st.markdown("---")
        st.markdown("### ✨ New Features")
        st.caption("🎭 Sentiment Analysis\n📄 PDF Report Export")

    # Main content
    if uploaded_file is not None:
        # Process chat file
        with st.spinner('🔄 Processing chat file...'):
            df, message = preprocess_chat(uploaded_file.read())

        if df is None:
            st.error(f"❌ {message}")
            return

        st.success(message)

        # Sidebar - Filters
        with st.sidebar:
            st.markdown("---")
            st.header("👥 Filters")

            users = ['All Users'] + sorted(df[~df['IsSystem']]['User'].unique().tolist())
            selected_user = st.selectbox("User:", users)

            min_date = df['DateTime'].min().date()
            max_date = df['DateTime'].max().date()
            date_range = st.date_input(
                "Date range:",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date
            )

        # Apply filters
        filtered_df = df[df['User'] == selected_user].copy() if selected_user != 'All Users' else df.copy()

        if len(date_range) == 2:
            filtered_df = filtered_df[
                (filtered_df['DateTime'].dt.date >= date_range[0]) &
                (filtered_df['DateTime'].dt.date <= date_range[1])
                ]

        # Overview Statistics
        st.header("📊 Overview Statistics")
        stats = basic_stats(filtered_df)
        user_data = user_stats(df)

        cols = st.columns(len(stats))
        for col, (key, value) in zip(cols, stats.items()):
            col.metric(key, value)

        # NEW: PDF Export Button
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            if st.button("📄 Generate PDF Report", use_container_width=True):
                with st.spinner("Generating PDF..."):
                    # Analyze sentiment for PDF
                    df_sentiment = analyze_sentiment(filtered_df)
                    sentiment_stats = sentiment_summary_stats(df_sentiment)

                    # Generate PDF
                    pdf_bytes = generate_pdf_report(stats, user_data, sentiment_stats)

                    st.download_button(
                        label="⬇️ Download PDF",
                        data=pdf_bytes,
                        file_name=f"chat_analysis_{df['DateTime'].min().strftime('%Y%m%d')}.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )

        # Tabs for different analyses - UPDATED with Sentiment tab
        tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10 = st.tabs([
            "👤 Users", "📅 Timeline", "🕐 Time",
            "💬 Content", "🎭 Sentiment", "🌐 Network",
            "💡 Conversations", "🏷️ Entities", "🔀 Flow",
            "🤖 AI Insights"
        ])

        with tab1:
            render_user_analysis(df)

        with tab2:
            render_timeline_analysis(filtered_df)

        with tab3:
            render_time_patterns(filtered_df)

        with tab4:
            render_content_analysis(filtered_df)

        with tab5:
            render_sentiment_analysis(filtered_df)

        with tab6:
            render_network_analysis(df)

        with tab7:
            render_conversations_tab(filtered_df)

        with tab8:
            render_entities_tab(filtered_df)

        with tab9:
            render_flow_tab(df)

        with tab10:
            render_ai_insights_tab(filtered_df)

    else:
        # Welcome screen
        st.info("👈 Upload a WhatsApp chat export file to begin")
        st.markdown("---")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown("### 📊 Analysis\n- Message statistics\n- User activity\n- Timelines")
        with col2:
            st.markdown("### 📈 Insights\n- Heatmaps\n- Response times\n- Patterns")
        with col3:
            st.markdown("### 🎨 Visuals\n- Word clouds\n- Emojis\n- Networks")
        with col4:
            st.markdown("### 🎭 Sentiment\n- Emotion analysis\n- Mood trends\n- PDF reports")


def render_user_analysis(df):
    """Render user analysis tab"""
    st.subheader("Top Active Users")
    user_msg_count, user_avg_words, user_media, _ = user_stats(df)

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            x=user_msg_count.index, y=user_msg_count.values,
            labels={'x': 'User', 'y': 'Messages'},
            title='📨 Messages by User'
        )
        fig.update_traces(marker_color='#FF6B6B')
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(
            x=user_avg_words.index, y=user_avg_words.values,
            labels={'x': 'User', 'y': 'Avg Words'},
            title='📝 Avg Message Length'
        )
        fig.update_traces(marker_color='#4ECDC4')
        st.plotly_chart(fig, use_container_width=True)


def render_timeline_analysis(filtered_df):
    """Render timeline analysis tab"""
    st.subheader("Activity Over Time")

    fig = activity_timeline(filtered_df)
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        fig = monthly_activity(filtered_df)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🔥 Most Active Days")
        st.dataframe(most_active_days(filtered_df), use_container_width=True, hide_index=True)


def render_time_patterns(filtered_df):
    """Render time patterns tab"""
    st.subheader("Time Patterns")

    col1, col2 = st.columns(2)

    with col1:
        fig = hourly_activity(filtered_df)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        df_user = filtered_df[~filtered_df['IsSystem']]
        day_activity = df_user['DayName'].value_counts()
        ordered_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_activity = day_activity.reindex([d for d in ordered_days if d in day_activity.index])

        fig = px.bar(
            x=day_activity.index, y=day_activity.values,
            labels={'x': 'Day', 'y': 'Messages'},
            title='📆 By Day of Week'
        )
        fig.update_traces(marker_color='#95E1D3')
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("🌡️ Weekly Heatmap")
    fig = weekly_activity_heatmap(filtered_df)
    st.plotly_chart(fig, use_container_width=True)


def render_content_analysis(filtered_df):
    """Render content analysis tab"""
    st.subheader("Content Analysis")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("☁️ Word Cloud (Hinglish + English)")
        fig = generate_wordcloud_fig(filtered_df)
        if fig:
            st.pyplot(fig)
            plt.close()
        else:
            st.info("Not enough text data")

    with col2:
        st.subheader("😊 Top Emojis")
        emoji_df, emoji_user_df = emoji_analysis(filtered_df)
        if emoji_df is not None:
            st.dataframe(emoji_df, use_container_width=True, hide_index=True)
        else:
            st.info("No emojis found")


def render_sentiment_analysis(filtered_df):
    """Render sentiment analysis tab - NEW"""
    st.subheader("🎭 Sentiment Analysis")

    with st.spinner("Analyzing sentiment..."):
        df_sentiment = analyze_sentiment(filtered_df)
        sentiment_stats = sentiment_summary_stats(df_sentiment)

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Positive", f"{sentiment_stats['Positive']} ({sentiment_stats['Positive %']}%)")
    col2.metric("Negative", f"{sentiment_stats['Negative']} ({sentiment_stats['Negative %']}%)")
    col3.metric("Neutral", f"{sentiment_stats['Neutral']} ({sentiment_stats['Neutral %']}%)")
    col4.metric("Avg Sentiment", sentiment_stats['Avg Sentiment'])

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        fig = sentiment_distribution(df_sentiment)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = user_sentiment_comparison(df_sentiment)
        st.plotly_chart(fig, use_container_width=True)

    # Sentiment over time
    fig = sentiment_over_time(df_sentiment)
    st.plotly_chart(fig, use_container_width=True)

    # Sentiment heatmap
    fig = sentiment_heatmap(df_sentiment)
    st.plotly_chart(fig, use_container_width=True)

    # Most positive/negative messages
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("😊 Most Positive Messages")
        most_positive, _ = most_positive_negative_messages(df_sentiment, n=5)
        for idx, row in most_positive.iterrows():
            with st.expander(f"{row['User']} ({row['Sentiment']:.3f})"):
                st.write(row['Message'])
                st.caption(f"Date: {row['DateTime'].strftime('%Y-%m-%d %H:%M')}")

    with col2:
        st.subheader("😔 Most Negative Messages")
        _, most_negative = most_positive_negative_messages(df_sentiment, n=5)
        for idx, row in most_negative.iterrows():
            with st.expander(f"{row['User']} ({row['Sentiment']:.3f})"):
                st.write(row['Message'])
                st.caption(f"Date: {row['DateTime'].strftime('%Y-%m-%d %H:%M')}")


def render_network_analysis(df):
    """Render network analysis tab"""
    st.subheader("User Interaction Network")

    fig = interaction_network(df)
    if fig:
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Need at least 2 users")


def render_advanced_insights(filtered_df, df):
    """Render advanced insights tab"""
    st.subheader("⚡ Advanced Insights")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⏱️ Response Times")
        avg_response = response_time_analysis(df)
        if avg_response is not None:
            st.dataframe(
                pd.DataFrame({
                    'User': avg_response.index,
                    'Median Response (min)': avg_response.values.round(1)
                }),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Not enough data")

    with col2:
        st.subheader("📊 Message Length Distribution")
        df_user = filtered_df[~filtered_df['IsSystem']]
        fig = px.histogram(
            df_user, x='Word_Count', nbins=50,
            title='Distribution',
            labels={'Word_Count': 'Words'}
        )
        fig.update_traces(marker_color='#9B59B6')
        st.plotly_chart(fig, use_container_width=True)


def render_conversations_tab(filtered_df):
    """Render conversation analytics - NEW"""
    st.subheader("💡 Conversation Analytics")

    with st.spinner("Analyzing conversations..."):
        # Detect conversations
        df_conversations = detect_conversations(filtered_df)
        conv_summary, conv_stats = conversation_statistics(df_conversations)

        # Detect questions
        df_questions = detect_questions(filtered_df)
        qa_summary, user_questions, responders = question_answer_analysis(df_questions)

    # Conversation Summary Metrics
    st.markdown("### 📊 Conversation Summary")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Conversations", conv_summary['Total Conversations'])
    col2.metric("Avg Messages", conv_summary['Avg Messages/Conversation'])
    col3.metric("Avg Duration (min)", conv_summary['Avg Duration (min)'])
    col4.metric("Longest Chat", f"{conv_summary['Longest Conversation']} msgs")

    st.markdown("---")

    # Question-Answer Analysis
    st.markdown("### ❓ Question-Answer Patterns")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Questions", qa_summary['Total Questions'])
    col2.metric("Questions %", f"{qa_summary['Questions %']}%")
    col3.metric("Response Rate", f"{qa_summary['Response Rate']}%")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Top Questioners")
        if len(user_questions) > 0:
            q_df = pd.DataFrame({
                'User': user_questions.index[:10],
                'Questions': user_questions.values[:10]
            })
            st.dataframe(q_df, use_container_width=True, hide_index=True)

    with col2:
        st.subheader("Top Responders")
        if len(responders) > 0:
            r_df = pd.DataFrame({
                'User': responders.index[:10],
                'Responses': responders.values[:10]
            })
            st.dataframe(r_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        fig = conversation_length_distribution(conv_stats)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = conversation_duration_chart(conv_stats)
        st.plotly_chart(fig, use_container_width=True)

    # Timeline
    fig = conversation_timeline(df_conversations)
    st.plotly_chart(fig, use_container_width=True)

    # Longest inactive periods
    st.markdown("### 😴 Longest Inactive Periods")
    inactive = inactive_periods(filtered_df)
    st.dataframe(inactive.head(5), use_container_width=True, hide_index=True)


def render_entities_tab(filtered_df):
    """Render entity recognition - NEW"""
    st.subheader("🏷️ Named Entity Recognition")

    st.info("🔍 Extracting people, places, and organizations mentioned in chat...")

    with st.spinner("Loading NLP model and extracting entities..."):
        nlp = load_spacy_model()
        entity_counts = extract_entities(filtered_df, nlp)
        summary = entity_summary(entity_counts)

    if not entity_counts:
        st.warning("No entities found in the chat.")
        return

    # Entity Summary
    st.markdown("### 📋 Entity Summary")
    cols = st.columns(len(summary))
    for col, (key, value) in zip(cols, summary.items()):
        col.metric(key, value)

    st.markdown("---")

    # Entity Distribution
    col1, col2 = st.columns([1, 2])

    with col1:
        fig = entity_type_distribution(entity_counts)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 🔍 Entity Details")

        entity_type = st.selectbox(
            "Select Entity Type:",
            ["PERSON", "ORG", "GPE", "DATE", "MONEY", "PRODUCT", "EVENT"]
        )

        entities_df = top_entities_by_type(entity_counts, entity_type, top_n=15)
        if not entities_df.empty:
            st.dataframe(entities_df, use_container_width=True, hide_index=True)
        else:
            st.info(f"No {entity_type} entities found.")

    st.markdown("---")

    # Detailed Lists
    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("👥 People Mentioned")
        people_df = extract_people(entity_counts)
        if people_df is not None:
            st.dataframe(people_df.head(10), use_container_width=True, hide_index=True)
        else:
            st.info("No people found")

    with col2:
        st.subheader("📍 Locations Mentioned")
        locations_df = extract_locations(entity_counts)
        if locations_df is not None:
            st.dataframe(locations_df.head(10), use_container_width=True, hide_index=True)
        else:
            st.info("No locations found")

    with col3:
        st.subheader("🏢 Organizations Mentioned")
        orgs_df = extract_organizations(entity_counts)
        if orgs_df is not None:
            st.dataframe(orgs_df.head(10), use_container_width=True, hide_index=True)
        else:
            st.info("No organizations found")


def render_flow_tab(df):
    """Render message flow Sankey diagram - NEW"""
    st.subheader("🔀 Message Flow Diagram")

    st.info("📊 This diagram shows who typically responds to whom in the conversation")

    with st.spinner("Creating flow diagram..."):
        # Check number of users
        num_users = df[~df['IsSystem']]['User'].nunique()

        if num_users < 2:
            st.warning("Need at least 2 users to show message flow.")
            return

        # Use appropriate Sankey
        if num_users <= 5:
            fig = create_simplified_sankey(df)
        else:
            fig = create_sankey_diagram(df, top_n=10)

    if fig:
        st.plotly_chart(fig, use_container_width=True)

        # Flow statistics table
        st.markdown("### 📈 Top Message Flows")
        flow_stats = message_flow_stats(df)
        st.dataframe(flow_stats, use_container_width=True, hide_index=True)

        st.markdown("""
        **How to read this diagram:**
        - Each colored block represents a user
        - The bands show message flow (who messages after whom)
        - Thicker bands = more messages in that direction
        - Helps identify conversation patterns and response dynamics
        """)
    else:
        st.warning("Not enough interaction data to create flow diagram.")

if __name__ == "__main__":
    main()
