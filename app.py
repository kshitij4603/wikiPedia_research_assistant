import streamlit as st
import wikipediaapi

from fpdf import FPDF

st.set_page_config(page_title="Market Research Assistant", layout="wide")

# Sidebar for configuration
with st.sidebar:
    st.title("⚙️ Configuration")
    llm_choice = st.selectbox("Select LLM", ["Gemini 1.5 Flash"]) # Final version: 1 model
    api_key = st.text_input("Enter API Key", type="password")
    
    st.info("The selected LLM will be listed in the final PDF report.")

st.title("📊 Industry Market Research Assistant")

industry = st.text_input("Which industry would you like to research?", placeholder="e.g., Vertical Farming")

if not industry:
    st.warning("Please enter an industry to begin.")
    st.stop() # Prevents Step 2 and 3 from running

# wikipedia data retrieval logic
def get_wiki_data(query):
    # Specify a user agent as per Wikipedia's policy
    wiki = wikipediaapi.Wikipedia(user_agent="MarketResearchBot/1.0", language='en')
    search_results = wiki.page(query) # This is a simplified search logic
    
    # In a real app, you'd use a search loop to get the top 5
    # For now, let's assume we display 5 links:
    urls = [f"https://en.wikipedia.org/wiki/{query.replace(' ', '_')}"] # Mockup for logic
    return urls

if industry:
    st.subheader("🔗 Top 5 Wikipedia Sources")
    urls = get_wiki_data(industry)
    for url in urls:
        st.write(f"- {url}")

        

def create_pdf(text, model_name):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=f"Market Report: {industry}", ln=True, align='C')
    pdf.set_font("Arial", size=10)
    pdf.cell(200, 10, txt=f"LLM Used: {model_name}", ln=True, align='R')
    pdf.ln(10)
    pdf.multi_cell(0, 10, txt=text)
    return pdf.output()

if st.button("Generate Report"):
    # 1. Fetch text from Wiki
    # 2. Call LLM (using api_key from sidebar)
    # 3. Display report
    # 4. Provide download button for PDF
    pass