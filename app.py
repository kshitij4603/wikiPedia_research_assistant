import streamlit as st
import wikipedia
from fpdf import FPDF
import google.generativeai as genai
from openai import OpenAI
import io

# --- 1. UI & SIDEBAR CONFIGURATION ---
# This fulfills Q0: Creating the sidebar with model selection and API key input.
st.set_page_config(page_title="Market Research Assistant", layout="wide")

with st.sidebar:
    st.title("⚙️ Settings")
    # Dropdown for model provider
    provider = st.selectbox("Select LLM Provider", ["Gemini", "OpenAI"])
    
    # Text field for API key (type="password" hides characters)
    api_key = st.text_input(f"Enter {provider} API Key", type="password")
    
    st.markdown("---")
    st.info("The final report will state which LLM was used.")

# --- 2. WIKIPEDIA DATA RETRIEVAL ---
# This fulfills Q2: Returning the URLs of the five most relevant Wikipedia pages.
def get_market_data(industry_name):
    try:
        # Search for top 5 titles
        search_results = wikipedia.search(industry_name, results=5)
        
        urls = []
        combined_text = ""
        
        for title in search_results:
            try:
                page = wikipedia.page(title, auto_suggest=False)
                urls.append(page.url)
                # We limit the text per page to avoid hitting LLM token limits
                combined_text += f"\nSource: {page.title}\n{page.summary}\n"
            except:
                continue
                
        return urls, combined_text
    except Exception as e:
        return [], str(e)
    
def is_valid_industry(industry_name, model_provider, user_key):
    """Uses the selected LLM to verify if the input is actually an industry."""
    prompt = f"Is '{industry_name}' a valid industry, market, or business sector? Answer strictly with 'Yes' or 'No'."
    
    try:
        if model_provider == "Gemini":
            genai.configure(api_key=user_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            answer = response.text.strip().lower()
        else:
            client = OpenAI(api_key=user_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}]
            )
            answer = response.choices[0].message.content.strip().lower()
            
        return "yes" in answer
    except Exception as e:
        # If the API fails, we let it pass to avoid breaking the app completely
        return True

# --- 3. REPORT GENERATION ENGINE ---
# This fulfills Q3: Generating a report < 500 words based on Wiki data.
def generate_report(context, model_provider, user_key):
    prompt = f"""
    You are a professional Business Analyst. 
    Write a market research report based ONLY on the following Wikipedia data:
    
    {context}
    
    The report must be less than 500 words and follow a professional structure 
    (Executive Summary, Industry Trends, Challenges).
    """
    
    if model_provider == "Gemini":
        genai.configure(api_key=user_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        return response.text
    else:
        client = OpenAI(api_key=user_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": "You are a business analyst."},
                      {"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

# --- 4. MAIN APPLICATION INTERFACE ---
st.title("📊 Market Research Assistant")
st.write("Retrieve industry insights and generate professional reports instantly.")

# Q1: Industry input and validation
industry = st.text_input("Enter the Industry you want to research:", placeholder="e.g., Electric Vehicles")

if st.button("Generate Market Report"):
    # Step 1a: Check if text field is empty
    if not industry:
        st.error("Please provide an industry name.")
    elif not api_key:
        st.warning(f"Please enter your {provider} API key in the sidebar.")
    else:
        with st.spinner("Validating industry..."):
            # Step 1b: Check if the text is actually an industry using the LLM
            valid = is_valid_industry(industry, provider, api_key)
            
        if not valid:
            # Stops execution and displays the requested error message
            st.error("Not an industry") 
        else:
            with st.spinner("Fetching Wikipedia data..."):
                # Step 2: Retrieve 5 most relevant URLs
                urls, context_text = get_market_data(industry)
                
                if urls:
                    st.success(f"Found {len(urls)} relevant sources.")
                    st.subheader("🔗 Research Sources")
                    for url in urls:
                        st.write(f"- {url}")
                    
                    # Step 3: Generate the Report
                    with st.spinner("Analyzing data and writing report..."):
                        report = generate_report(context_text, provider, api_key)
                        
                        st.markdown("---")
                        st.subheader("📝 Final Industry Report")
                        st.markdown(report)
                        
                        # Word count validation
                        word_count = len(report.split())
                        st.caption(f"Word count: {word_count} words | Model used: {provider}")

                        # --- 5. PDF GENERATION & DOWNLOAD ---
                        # Fulfills requirement: state the LLM in the PDF.
                        pdf = FPDF()
                        pdf.add_page()
                        pdf.set_font("Arial", 'B', 16)
                        pdf.cell(200, 10, txt="Market Research Report", ln=True, align='C')
                        
                        pdf.set_font("Arial", size=10)
                        pdf.cell(200, 10, txt=f"Industry: {industry}", ln=True)
                        pdf.cell(200, 10, txt=f"LLM Used: {provider}", ln=True)
                        pdf.ln(10)
                        
                        pdf.set_font("Arial", size=12)
                        # multi_cell handles text wrapping for the report
                        pdf.multi_cell(0, 10, txt=report.encode('latin-1', 'ignore').decode('latin-1'))
                        
                        # Convert PDF to bytes for download_button
                        pdf_output = bytes(pdf.output())
                        st.download_button(
                            label="📥 Download Report as PDF",
                            data=pdf_output,
                            file_name=f"{industry}_Market_Report.pdf",
                            mime="application/pdf"
                        )
                else:
                    st.error("Could not find enough Wikipedia data for this industry.")