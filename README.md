# WhatsApp Chat Analyzer Pro

A modular, production-ready WhatsApp chat analyzer built with Streamlit. Supports **Hinglish + English** with comprehensive stopword filtering.

## 📁 Project Structure

```
whatsapp-chat-analysis/
│
├── config.py              # Configuration & constants
├── preprocessor.py        # Data parsing & preprocessing
├── analytics.py           # Statistical analysis functions
├── visualizations.py      # Visualization functions
├── app.py                 # Main Streamlit application
└── README.md             # This file
```

## 🧩 Module Overview

### 1. **config.py** - Configuration & Constants
- Hinglish + English stopwords (1000+ words)
- System message patterns
- Date/time format patterns
- Regex patterns for parsing
- URL, emoji, and media patterns

### 2. **preprocessor.py** - Data Preprocessing
- `preprocess_chat()` - Main parsing function
  - Multi-line message support
  - Multiple date/time format handling
  - System message filtering
  - DateTime feature extraction

### 3. **analytics.py** - Statistical Analysis
- `basic_stats()` - Overall chat statistics
- `user_stats()` - Per-user metrics
- `emoji_analysis()` - Emoji usage patterns
- `most_active_days()` - Peak activity days
- `response_time_analysis()` - Response time metrics
- `conversation_starters()` - Who initiates conversations

### 4. **visualizations.py** - Data Visualization
- `generate_wordcloud_fig()` - Word cloud with Hinglish filtering
- `activity_timeline()` - Daily activity chart
- `weekly_activity_heatmap()` - Hour x Day heatmap
- `monthly_activity()` - Monthly distribution
- `hourly_activity()` - Hourly patterns
- `interaction_network()` - User interaction graph

### 5. **app.py** - Main Application
- Streamlit UI configuration
- File upload handling
- Tab organization
- Rendering functions for each analysis section

## 🚀 How to Run

```bash
# Install dependencies
pip install streamlit pandas matplotlib seaborn wordcloud plotly networkx

# Run the app
streamlit run app.py
```

## 📊 Features

✅ **Multi-format Support** - Handles 12+ date/time formats (iOS, Android, different regions)  
✅ **Multi-line Messages** - Correctly parses messages spanning multiple lines  
✅ **System Message Filtering** - Removes WhatsApp system notifications  
✅ **Hinglish + English** - Comprehensive stopword filtering for word clouds  
✅ **6 Analysis Tabs:**
- User Analysis (activity, message length, media sharing)
- Timeline Analysis (daily, monthly trends)
- Time Patterns (hourly, weekly heatmaps)
- Content Analysis (word clouds, emojis)
- Network Graph (user interactions)
- Advanced Insights (response times, distributions)

## 🛠️ How to Extend

### Add a New Visualization

1. Add function to `visualizations.py`:
```python
def my_new_viz(df):
    # Your visualization code
    return fig
```

2. Import in `app.py`:
```python
from visualizations import my_new_viz
```

3. Use in a tab:
```python
fig = my_new_viz(filtered_df)
st.plotly_chart(fig, use_container_width=True)
```

### Add a New Metric

1. Add function to `analytics.py`:
```python
def my_new_metric(df):
    # Your analysis code
    return result
```

2. Import and use in `app.py`

### Add Configuration

Add constants to `config.py` and import where needed:
```python
from config import MY_NEW_CONSTANT
```

## 📝 Export WhatsApp Chat

**iOS:**
1. Open the chat
2. Tap contact/group name at top
3. Scroll and tap **Export Chat**
4. Choose **Without Media**
5. Save and upload to analyzer

**Android:**
1. Open the chat
2. Tap ⋮ (three dots) menu
3. Select **More** → **Export Chat**
4. Choose **Without Media**
5. Save and upload to analyzer

## 🔧 Troubleshooting

**Error: Can only use .dt accessor with datetimelike values**
- Fixed in `preprocessor.py` by initializing `df['DateTime'] = pd.NaT`

**Date parsing fails**
- Check your chat export format matches supported patterns in `config.MESSAGE_PATTERNS`
- Add your format to `config.DATETIME_FORMATS` if needed

**Word cloud shows common words**
- Add words to `config.HINGLISH_STOPWORDS`

## 📦 Dependencies

```
streamlit
pandas
matplotlib
seaborn
wordcloud
plotly
networkx
```

## 🎯 Why Modular?

- **Easy to maintain** - Each module has a single responsibility
- **Easy to test** - Test individual functions independently
- **Easy to extend** - Add features without touching other modules
- **Easy to understand** - Clear separation of concerns
- **Reusable** - Use analytics/viz functions in other projects

## 🤝 Contributing

Feel free to add new features, visualizations, or improvements!

## 📄 License

MIT License - Free to use and modify
