# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Common commands

### Environment setup

- Install Python dependencies:
  - `pip install -r requirements.txt`
- For the AI summary tab (in `ai_insights.py`), you also need the Hugging Face transformers stack:
  - `pip install transformers`

### Run the Streamlit app

- Start the main app (development and manual testing):
  - `streamlit run app.py`

### Linting, type checks, and tests

- There is no configured linter, formatter, or test suite in this repo (no `tests/`, `pytest.ini`, `setup.cfg`, or similar). If you introduce tooling such as `pytest`, `ruff`, or `mypy`, also update this section with the appropriate commands (including how to run a single test).

## High-level architecture

This is a single-process Streamlit application that ingests exported WhatsApp chat `.txt` files, normalizes them into a Pandas `DataFrame`, and then fans out into multiple analysis and visualization modules. Everything downstream of preprocessing expects a shared tabular schema.

At a high level, the data flow is:

1. **File upload & decoding** (in `app.py` → `preprocess_chat` in `preprocessor.py`).
2. **Parsing & enrichment** into a normalized `DataFrame` with time and text features.
3. **Analysis layers** (statistics, sentiment, conversations, entities, flow) that operate purely on that `DataFrame`.
4. **Visualization & reporting layers** (Plotly, Matplotlib, NetworkX, PDF, and AI summarization).
5. **Streamlit UI** that wires these analyses into tabs and controls.

Understanding and preserving the `DataFrame` schema used across modules is the key to safely extending the app.

### Core data model

The canonical chat table is produced by `preprocess_chat` and is used everywhere. Important columns that other modules depend on:

- `DateTime` (`datetime64[ns]`): full timestamp of each message.
- `Date_Only` (`date`): date component, used for grouping and trends.
- `User` (`str`): sender display name.
- `Message` (`str`): raw message text (system messages are not removed, but flagged).
- `IsSystem` (`bool`): `True` for WhatsApp system messages (joins, subject changes, etc.).
- `Year`, `Month`, `Day`, `Hour` (`int`): time-derived features for grouping.
- `DayName`, `MonthName` (`str`): human-readable day/month labels.
- `Word_Count`, `Char_Count` (`int`): per-message text length features.

Most analysis functions assume these columns exist and that `DateTime` is a valid datetime. When editing `preprocess_chat` or adding transforms, avoid changing these names or types unless you also update all consumers.

The `config.py` module centralizes cross-cutting constants:

- `HINGLISH_STOPWORDS`: large Hinglish + English stopword set shared by the word cloud and other text-based analysis.
- `SYSTEM_MESSAGE_PATTERNS`: substrings used to flag system messages.
- `MESSAGE_PATTERNS`, `DATETIME_FORMATS`: reference patterns for WhatsApp export formats; the parser in `preprocessor.py` mirrors and extends these.
- `EMOJI_PATTERN`, `URL_PATTERN`, `MEDIA_PATTERNS`: regexes used to detect emojis, URLs, and media placeholders.

### Parsing and preprocessing (`preprocessor.py`)

`preprocess_chat(file_content)` is the only entrypoint for raw chat files and is cached with `st.cache_data`.

Key responsibilities:

- Robust decoding of uploaded bytes:
  - Tries UTF-8, then UTF-16 (common for iOS exports), then Latin-1.
- Regex-based parsing supporting multiple WhatsApp formats:
  - iPhone bracketed style (`[1/15/24, 10:30:45 PM] Name: Message`).
  - Android dash style (`1/15/24, 10:30 PM - Name: Message`).
  - Variations with seconds and `-` date separators.
- Multi-line messages:
  - Lines that do not match any header regex are appended to the previous message.
- System message identification using `SYSTEM_MESSAGE_PATTERNS`.
- Datetime parsing:
  - Initializes `df['DateTime'] = pd.NaT` (critical to avoid `.dt` accessor errors noted in `README.md`).
  - Iterates over a rich list of `datetime_formats` (iOS/Android, 12/24h, `/` and `-`) and fills in `DateTime` where parsing succeeds.
  - Drops rows where `DateTime` remains null and reports how many were filtered out.
- Feature engineering:
  - Adds all the time and length features listed in the **Core data model** section.

If you change parsing or add support for new export formats, ensure `DateTime` stays `datetime64` and the downstream features are updated consistently.

### Analytics and statistics (`analytics.py`)

This module provides numeric metrics on the parsed `DataFrame`:

- `basic_stats(df)`:
  - Filters out system messages.
  - Counts media placeholders using `MEDIA_PATTERNS`.
  - Extracts URLs using `URL_PATTERN`.
  - Computes total word count (excluding media-only messages).
  - Builds a human-readable date range and median inter-message response time.
- `user_stats(df)`:
  - Top users by message count.
  - Average words per message per user.
  - Media messages per user.
  - Per-user-by-hour activity (used by the UI).
- `emoji_analysis(df)`, `most_active_days(df)`, `response_time_analysis(df)`, `conversation_starters(df)` implement auxiliary metrics that are rendered in `app.py`.

Pattern for adding new metrics:

- Implement a pure function here that accepts the canonical `DataFrame` and returns either a scalar/`dict` or small `DataFrame`.
- Wire it into `app.py` via a `render_*` helper and an appropriate tab.

### Visualization layer (`visualizations.py`, `sankey_viz.py`)

Visualization code is split into two modules:

- `visualizations.py` contains standard charts:
  - Word cloud via `WordCloud` using `HINGLISH_STOPWORDS` and excluding media messages.
  - Daily timeline (`activity_timeline`) based on `Date_Only`.
  - Weekly heatmap on `[DayName x Hour]` pivots.
  - Monthly and hourly activity distributions.
  - NetworkX-powered interaction graph showing who responds to whom.
- `sankey_viz.py` focuses on message flow diagrams:
  - `create_sankey_diagram(df, top_n)` for larger groups using top `n` users.
  - `create_simplified_sankey(df)` for small groups (≤5 users).
  - `message_flow_stats(df)` for tabular summaries of directional message counts.

All visualization functions:

- Expect the canonical `DataFrame` (often with system messages filtered out internally).
- Return Matplotlib or Plotly `Figure` objects that `app.py` renders.

When adding new visuals, follow this pattern: compute groupings in Pandas, build a Plotly/Matplotlib figure, and expose a single function that `app.py` can call.

### Sentiment analysis (`sentiment.py`)

This layer augments messages with sentiment scores using VADER and exposes several plotting helpers:

- `analyze_sentiment(df)` (cached with `st.cache_data`):
  - Filters out system messages.
  - Computes a VADER `compound` score per message.
  - Adds `Sentiment` (float) and `Sentiment_Category` (`Positive`/`Negative`/`Neutral`).
- `sentiment_summary_stats(df_sentiment)` returns counts, percentages, and average score.
- `sentiment_over_time`, `sentiment_distribution`, `user_sentiment_comparison`, `sentiment_heatmap`, and `most_positive_negative_messages` provide visual and tabular views used in the **Sentiment** tab and the PDF report.

If you change how sentiment is computed or classified, ensure the `Sentiment` and `Sentiment_Category` columns remain available for the UI and PDF generator.

### Conversation-level analytics (`conversation_analytics.py`)

This module interprets the chat as a sequence of conversation threads and Q&A interactions:

- `detect_conversations(df, gap_hours=1)`:
  - Sorts user messages by `DateTime` and segments them into conversations whenever the gap exceeds `gap_hours`.
  - Adds `ConversationID` to each message.
- `conversation_statistics(df_conversations)`:
  - Aggregates per-conversation message count, duration, and user count.
  - Returns both a summary `dict` and a per-conversation `DataFrame` used for charts.
- `conversation_starters_advanced`, `detect_questions`, `question_answer_analysis`:
  - Identify who tends to start conversations and ask/answer questions.
  - `detect_questions` combines simple punctuation and regex heuristics (including Hinglish question words).
- `conversation_length_distribution`, `conversation_duration_chart`, `conversation_timeline`, `inactive_periods`:
  - Higher-level time-series and distribution visuals used in the **Conversations** tab.

These functions assume well-formed `DateTime` and `IsSystem` flags and should be kept in sync with any changes to preprocessing.

### Entity extraction (`entity_extraction.py`)

Named Entity Recognition is implemented with spaCy and heavily cached because it is expensive:

- `load_spacy_model()` (`st.cache_resource`):
  - Loads `en_core_web_sm`; if missing, triggers `python -m spacy download en_core_web_sm` via `subprocess`.
- `extract_entities(df, _nlp)` (`st.cache_data`):
  - Concatenates all non-system messages.
  - Processes text in large chunks and builds a `dict[label -> Counter(text)]`.
- Helper functions such as `entity_summary`, `top_entities_by_type`, `entity_type_distribution`, `entity_timeline`, `entity_by_user`, `extract_people`, `extract_locations`, `extract_organizations`:
  - Summarize entities by type, user, and over time for the **Entities** tab.

Be aware that the first run may be slow or attempt to download the spaCy model. When editing this module, keep the caching decorators aligned with Streamlit’s guidance to avoid recomputing NER on each interaction.

### PDF reporting (`pdf_export.py`)

The PDF export path turns high-level stats and selected analysis results into a downloadable report:

- `ChatReportPDF` (subclass of `FPDF`):
  - Custom header/footer.
  - Section methods for titles, body text, and metric rows.
  - `clean_text` helper strips emojis and non–Latin-1 characters to avoid encoding errors.
- `generate_pdf_report(stats, user_stats_data, sentiment_stats=None)`:
  - Consumes output from `basic_stats`, `user_stats`, and `sentiment_summary_stats`.
  - Produces a PDF as bytes, which `app.py` exposes via `st.download_button`.

When you add new metrics that you want reflected in the PDF, extend the text sections in this module rather than re-implementing PDF logic elsewhere.

### AI-based chat summarization (`ai_insights.py`)

The AI Insights tab uses a Hugging Face summarization model to generate a natural-language summary of the chat:

- `get_summarizer` (`st.cache_resource`):
  - Loads `sshleifer/distilbart-cnn-6-6` via `transformers`.
- `text_chunker` splits long text into manageable chunks.
- `generate_chat_summary(df, ...)`:
  - Joins all non-system messages.
  - Summarizes each chunk and optionally truncates to a short, readable summary.
- `render_ai_insights_tab(filtered_df)` integrates this into the Streamlit UI.

This functionality requires the `transformers` library (and its dependencies). If the AI tab errors with missing imports, install `transformers` and restart the app.

### Streamlit application shell (`app.py`)

`app.py` orchestrates all the above modules and defines the end-user experience:

- Configures the page via `st.set_page_config` and injects CSS to ensure metric components are readable in light and dark modes.
- Sidebar:
  - File upload (`st.file_uploader`) and short export instructions for iOS/Android (mirrors `README.md`).
  - Feature highlights and basic configuration info.
- After upload:
  - Calls `preprocess_chat` and handles errors gracefully.
  - Builds user and date filters, storing the filtered `DataFrame` as `filtered_df`.
  - Computes overview stats and shows them as Streamlit metrics.
  - Provides a PDF report button that wires together analytics, sentiment, and PDF generation.
- Tabs:
  - `render_user_analysis` (Users), `render_timeline_analysis` (Timeline), `render_time_patterns` (Time), `render_content_analysis` (Content).
  - `render_sentiment_analysis` (Sentiment), `render_network_analysis` (Network).
  - `render_conversations_tab` (Conversations), `render_entities_tab` (Entities), `render_flow_tab` (Sankey Flow).
  - `render_ai_insights_tab` (AI Insights) from `ai_insights.py`.

When adding a new analysis feature, the usual pattern is:

1. Implement the core computation in an appropriate module (e.g., `analytics.py`, `sentiment.py`, or a new file).
2. Return either a `DataFrame`, `dict`, or `Figure`.
3. Add a `render_*` helper in `app.py` that calls into that module and constructs the Streamlit UI around it.
4. Wire the helper into an existing tab or a new tab.

## Notes derived from README.md

The `README.md` already contains user-facing documentation about:

- Project structure and module responsibilities (`config.py`, `preprocessor.py`, `analytics.py`, `visualizations.py`, `app.py`).
- How to run the Streamlit app and what dependencies are required.
- Troubleshooting tips, especially around date parsing and the `DateTime` column being initialized as `NaT`.
- Extension guidance (adding new visualizations, metrics, and configuration constants).

Future changes to those areas should stay consistent with the architecture described above; if you significantly restructure modules or the `DataFrame` schema, update both `README.md` and this `WARP.md` to keep them aligned.