# PHASE 2 INTEGRATION GUIDE

## 📦 New Files Created:

1. **conversation_analytics.py** - Conversation statistics & Q&A detection
2. **entity_extraction.py** - Named Entity Recognition (NER)
3. **sankey_viz.py** - Message flow Sankey diagram
4. **requirements-phase2.txt** - Updated dependencies

---

## 🚀 Step-by-Step Integration

### Step 1: Install New Dependencies

```bash
# Install spaCy
pip install spacy

# Download spaCy English model
python -m spacy download en_core_web_sm

# Verify installation
python -c "import spacy; print('✅ spaCy installed')"
```

### Step 2: Add New Imports to app.py

Add these imports at the top of your `app.py`:

```python
# Existing imports...
from sentiment import (...)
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
```

### Step 3: Update Tab Structure

Replace your existing tab line with:

```python
# OLD:
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "👤 Users", "📅 Timeline", "🕐 Time", 
    "💬 Content", "🎭 Sentiment", "🌐 Network", "⚡ Insights"
])

# NEW:
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs([
    "👤 Users", "📅 Timeline", "🕐 Time", 
    "💬 Content", "🎭 Sentiment", "🌐 Network", 
    "💡 Conversations", "🏷️ Entities", "🔀 Flow"
])
```

### Step 4: Add Conversation Analytics Tab

Add this function AFTER your existing render functions:

```python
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
```

### Step 5: Add Entity Recognition Tab

```python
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
```

### Step 6: Add Sankey Flow Tab

```python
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
```

### Step 7: Wire Up New Tabs in main()

Find your existing tab structure and add:

```python
with tab7:
    render_conversations_tab(filtered_df)

with tab8:
    render_entities_tab(filtered_df)

with tab9:
    render_flow_tab(df)
```

---

## 🎯 Complete Integration Checklist

- [ ] Install spaCy: `pip install spacy`
- [ ] Download model: `python -m spacy download en_core_web_sm`
- [ ] Copy 3 new files to project folder
- [ ] Add imports to `app.py`
- [ ] Update tab structure (9 tabs instead of 7)
- [ ] Add 3 new render functions
- [ ] Wire up new tabs in main()
- [ ] Test with sample chat

---

## 🧪 Testing

Run your app:
```bash
streamlit run app.py
```

Test each new tab:
1. **Conversations** - Should show conversation stats, Q&A analysis
2. **Entities** - Should extract people, places, organizations
3. **Flow** - Should show Sankey diagram of message patterns

---

## 🐛 Troubleshooting

### spaCy model not found
```bash
python -m spacy download en_core_web_sm
```

### Import errors
```python
# Make sure all 3 new files are in same directory as app.py
ls conversation_analytics.py entity_extraction.py sankey_viz.py
```

### Sankey diagram not showing
- Need at least 2 users
- Check if interactions exist between users

---

## 📊 What Users Will See

### Conversations Tab:
- Total conversations count
- Average messages per conversation
- Q&A statistics
- Conversation length distribution
- Inactive periods

### Entities Tab:
- People mentioned
- Places mentioned
- Organizations mentioned
- Entity distribution chart
- Detailed entity lists

### Flow Tab:
- Beautiful Sankey diagram
- Message flow statistics
- Visual conversation patterns

---

## 🎉 You're Done!

Your app now has:
✅ Phase 1: Sentiment Analysis + PDF Export
✅ Phase 2: Conversation Analytics + NER + Sankey Flow

Next: Deploy to Streamlit Cloud or implement AI features!
