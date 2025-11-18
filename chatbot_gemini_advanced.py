from google import genai
import yfinance as yf
from newsapi import NewsApiClient
import time

class InvestmentChatbot:
    def __init__(self, gemini_key, news_api_key):
        # 1. Initialize Clients
        self.client = genai.Client(api_key=gemini_key)
        self.newsapi = NewsApiClient(api_key=news_api_key)
        
        # 2. Setup Persona
        self.system_instruction = """
        You are 'Alpha Lens', a senior financial analyst AI.
        Your tone is professional, objective, and data-driven.
        
        PROTOCOLS:
        1. Greet users professionally (e.g., "Alpha Lens Online. Ready for analysis.")
        2. Provide 'Fundamental' (Long-term) and 'Technical' (Short-term) analysis.
        3. Use bullet points for clarity.
        4. End all advice with: "Note: This is AI-generated analysis, not financial advice."
        """
        
        # 3. Initialize Memory
        self.conversation_history = []
        self.document_context = ""
        self.document_name = ""
        self.document_metrics = {}

    def set_document_context(self, document_text, document_name, metrics):
        """Stores document context and resets chat history."""
        self.document_context = document_text
        self.document_name = document_name
        self.document_metrics = metrics
        self.reset_conversation()
        
        metrics_str = "\n".join([f"- {key}: {value}" for key, value in metrics.items()])
        context_message = f"""
**Document '{document_name}' has been successfully processed.**

Extracted Metrics:
{metrics_str}

You may now ask questions about this document.
"""
        return context_message

    def get_stock_data(self, ticker):
        """Gets data from Yahoo Finance and NewsAPI."""
        try:
            # Get Price from YFinance
            stock = yf.Ticker(ticker)
            price = stock.fast_info.last_price
            
            # Get News from NewsAPI
            news = self.newsapi.get_everything(q=ticker, language='en', sort_by='relevancy', page_size=3)
            headlines = "\n".join([f"- {a['title']}" for a in news['articles']])
            
            return f"""
            [LIVE DATA FOR {ticker.upper()}]
            Current Price: ${price:,.2f}
            Recent Headlines:
            {headlines}
            """
        except:
            return "Market data could not be retrieved."

    def get_response(self, user_message):
        """
        Main function to generate a response.
        Includes robust retry and fallback logic.
        """
        
        market_context = ""
        # Detect stock symbols (e.g., "Analyze AAPL")
        words = user_message.upper().split()
        for word in words:
            if word.isalpha() and 2 <= len(word) <= 5:
                data = self.get_stock_data(word)
                if "unavailable" not in data:
                    market_context = data
                    break

        # Build Prompt
        full_prompt = f"""
        {self.system_instruction}
        
        ---DOCUMENT CONTEXT---
        {self.document_context[:30000]}
        
        ---LIVE MARKET CONTEXT---
        {market_context}
        
        ---CHAT HISTORY---
        {self.conversation_history[-6:]}
        
        ---USER QUESTION---
        {user_message}
        """
        
        # Add to history BEFORE sending
        self.conversation_history.append(f"USER: {user_message}")

        # Smart Retry Loop (Handles 503/404 errors)
        models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash"]
        
        for model_name in models_to_try:
            for attempt in range(3):
                try:
                    response = self.client.models.generate_content(
                        model=model_name, 
                        contents=full_prompt
                    )
                    bot_response = response.text
                    self.conversation_history.append(f"ASSISTANT: {bot_response}")
                    return bot_response
                except Exception as e:
                    error_msg = str(e)
                    if "503" in error_msg: # Overloaded
                        time.sleep(2)
                        continue
                    elif "404" in error_msg: # Not Found
                        break # Try next model
                    else:
                        return f"An error occurred: {e}"
        
        return "⚠️ System Overloaded. All AI models are busy. Please try again."

    def generate_document_summary(self):
        """Generates a summary of the loaded document."""
        if not self.document_context:
            return "No document is loaded."
        
        prompt = f"""
        You are a financial analyst. Provide a detailed, professional summary of the
        following document. Structure your answer with an Executive Summary,
        Key Financials, and Risk Factors.
        
        DOCUMENT:
        {self.document_context[:50000]} 
        """
        return self.get_response(prompt) # Use get_response for retry logic

    def get_market_overview(self):
        """Gets S&P, NASDAQ, and top market news."""
        indices = {'S&P 500': '^GSPC', 'NASDAQ': '^IXIC'}
        overview = "--- 📈 **Market Overview** ---\n"
        
        for name, ticker in indices.items():
            try:
                stock = yf.Ticker(ticker)
                price = stock.fast_info.last_price
                change = price - stock.fast_info.previous_close
                percent_change = (change / stock.fast_info.previous_close) * 100
                emoji = "🟢" if change > 0 else "🔴"
                overview += f"**{name}:** {price:,.2f} ({percent_change:+.2f}%) {emoji}\n"
            except:
                overview += f"**{name}:** Data unavailable.\n"
        
        try:
            news = self.newsapi.get_top_headlines(category='business', language='en', page_size=3)
            headlines = "\n".join([f"- {a['title']}" for a in news['articles']])
            overview += f"\n--- 📰 **Top Business News** ---\n{headlines}"
        except:
            overview += "\nTop Business News unavailable."
            
        return overview

    def clear_document(self):
        self.document_context = ""
        self.document_name = ""
        self.document_metrics = {}

    def reset_conversation(self):
        self.conversation_history = []