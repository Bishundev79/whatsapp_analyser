# pdf_export.py
"""PDF report generation for WhatsApp chat analysis - Unicode Fixed"""

from fpdf import FPDF
from datetime import datetime
import io


class ChatReportPDF(FPDF):
    """Custom PDF class for chat reports with Unicode support"""

    def header(self):
        """Page header"""
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'WhatsApp Chat Analysis Report', 0, 1, 'C')
        self.set_font('Arial', 'I', 10)
        self.cell(0, 10, f'Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M")}', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        """Page footer"""
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def chapter_title(self, title):
        """Section title"""
        self.set_font('Arial', 'B', 14)
        self.set_fill_color(200, 220, 255)
        # Clean title for Latin-1 encoding
        clean_title = self.clean_text(title)
        self.cell(0, 10, clean_title, 0, 1, 'L', 1)
        self.ln(2)

    def chapter_body(self, body):
        """Section content"""
        self.set_font('Arial', '', 11)
        # Clean body text for Latin-1 encoding
        clean_body = self.clean_text(body)
        self.multi_cell(0, 6, clean_body)
        self.ln()

    def add_metric(self, label, value):
        """Add a metric row"""
        self.set_font('Arial', 'B', 11)
        clean_label = self.clean_text(label)
        clean_value = self.clean_text(str(value))
        self.cell(80, 8, clean_label + ':', 0, 0)
        self.set_font('Arial', '', 11)
        self.cell(0, 8, clean_value, 0, 1)

    @staticmethod
    def clean_text(text):
        """
        Clean text to be Latin-1 compatible
        Removes emojis and non-Latin characters
        """
        import re
        # Remove emojis and special Unicode characters
        emoji_pattern = re.compile("["
                                   u"\U0001F600-\U0001F64F"  # emoticons
                                   u"\U0001F300-\U0001F5FF"  # symbols & pictographs
                                   u"\U0001F680-\U0001F6FF"  # transport & map symbols
                                   u"\U0001F1E0-\U0001F1FF"  # flags
                                   u"\U00002702-\U000027B0"
                                   u"\U000024C2-\U0001F251"
                                   u"\U0001F900-\U0001F9FF"  # supplemental symbols
                                   u"\U0001FA00-\U0001FA6F"  # extended-A
                                   "]+", flags=re.UNICODE)

        # Remove emojis
        text = emoji_pattern.sub('', text)

        # Replace common Unicode characters with ASCII equivalents
        replacements = {
            '\u2018': "'", '\u2019': "'",  # Smart quotes
            '\u201c': '"', '\u201d': '"',  # Smart double quotes
            '\u2013': '-', '\u2014': '-',  # En/Em dash
            '\u2026': '...',  # Ellipsis
        }

        for unicode_char, ascii_char in replacements.items():
            text = text.replace(unicode_char, ascii_char)

        # Keep only Latin-1 compatible characters
        try:
            text.encode('latin-1')
            return text
        except UnicodeEncodeError:
            # If still has non-Latin-1 chars, replace with ?
            return text.encode('latin-1', errors='replace').decode('latin-1')


def generate_pdf_report(stats, user_stats_data, sentiment_stats=None):
    """
    Generate comprehensive PDF report with Unicode handling

    Args:
        stats: Basic statistics dictionary
        user_stats_data: Tuple of (msg_count, avg_words, media, activity)
        sentiment_stats: Optional sentiment statistics

    Returns:
        PDF bytes
    """
    pdf = ChatReportPDF()
    pdf.add_page()

    # Overview Section
    pdf.chapter_title('Overview Statistics')
    for key, value in stats.items():
        pdf.add_metric(key, value)
    pdf.ln(5)

    # User Analysis Section
    pdf.chapter_title('User Analysis')
    user_msg_count, user_avg_words, user_media, _ = user_stats_data

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'Top 5 Most Active Users:', 0, 1)
    pdf.set_font('Arial', '', 11)

    for i, (user, count) in enumerate(user_msg_count.head(5).items(), 1):
        # Clean user name for Latin-1
        clean_user = pdf.clean_text(str(user))
        pdf.cell(0, 6, f'{i}. {clean_user}: {count} messages', 0, 1)
    pdf.ln(5)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'Average Message Length:', 0, 1)
    pdf.set_font('Arial', '', 11)

    for i, (user, avg) in enumerate(user_avg_words.head(5).items(), 1):
        clean_user = pdf.clean_text(str(user))
        pdf.cell(0, 6, f'{i}. {clean_user}: {avg:.1f} words', 0, 1)
    pdf.ln(5)

    # Sentiment Analysis Section (if available)
    if sentiment_stats:
        pdf.chapter_title('Sentiment Analysis')
        pdf.add_metric('Average Sentiment', sentiment_stats['Avg Sentiment'])
        pdf.add_metric('Positive Messages', f"{sentiment_stats['Positive']} ({sentiment_stats['Positive %']}%)")
        pdf.add_metric('Negative Messages', f"{sentiment_stats['Negative']} ({sentiment_stats['Negative %']}%)")
        pdf.add_metric('Neutral Messages', f"{sentiment_stats['Neutral']} ({sentiment_stats['Neutral %']}%)")
        pdf.ln(5)

    # Key Insights Section
    pdf.chapter_title('Key Insights')
    insights_text = (
        f"* The chat contains {stats['Total Messages']} messages exchanged between {stats['Unique Users']} users.\n\n"
        f"* A total of {stats['Total Words']} words were shared during the conversation period.\n\n"
        f"* {stats['Media Shared']} media files (images, videos, etc.) were shared.\n\n"
        f"* {stats['URLs Shared']} URLs were exchanged in the conversation.\n\n"
        f"* Chat period: {stats['Date Range']}"
    )
    pdf.chapter_body(insights_text)

    if sentiment_stats:
        sentiment_insight = "\n\n* Overall sentiment: "
        if sentiment_stats['Avg Sentiment'] > 0.05:
            sentiment_insight += "Positive - The conversation has an overall positive tone."
        elif sentiment_stats['Avg Sentiment'] < -0.05:
            sentiment_insight += "Negative - The conversation has an overall negative tone."
        else:
            sentiment_insight += "Neutral - The conversation maintains a balanced tone."

        pdf.chapter_body(sentiment_insight)

    # Add note about special characters
    pdf.ln(10)
    pdf.set_font('Arial', 'I', 9)
    pdf.set_text_color(128, 128, 128)
    pdf.multi_cell(0, 5, 'Note: Emojis and special Unicode characters have been removed for PDF compatibility.')

    # Return PDF as bytes
    return pdf.output(dest='S').encode('latin-1')


def create_download_button(pdf_bytes, filename="chat_analysis_report.pdf"):
    """
    Helper function to create Streamlit download button

    Usage in app.py:
        from pdf_export import generate_pdf_report, create_download_button
        pdf = generate_pdf_report(stats, user_data, sentiment_stats)
        create_download_button(pdf)
    """
    import streamlit as st
    st.download_button(
        label="📄 Download PDF Report",
        data=pdf_bytes,
        file_name=filename,
        mime="application/pdf",
        use_container_width=True
    )
