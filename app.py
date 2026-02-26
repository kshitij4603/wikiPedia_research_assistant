import streamlit as st
import wikipedia
from fpdf import FPDF
from openai import OpenAI

# --- 1. UI & SIDEBAR CONFIGURATION ---
st.set_page_config(page_title="Market Research Assistant", layout="wide")

with st.sidebar:
    st.title("⚙️ Settings")
    # Fulfills Q0: Dropdown with only one LLM for the final version
    provider = st.selectbox("Select LLM Provider", ["OpenAI"])
    api_key = st.text_input(f"Enter {provider} API Key", type="password")
    
    st.markdown("---")
    st.info("The final report will state which LLM was used.")

# --- 2. VALIDATION FUNCTION ---
def validate_and_suggest_industry(industry_name, user_key):
    """Uses OpenAI to verify the industry. If invalid/typo, returns suggestions."""
    prompt = f"""
    Analyze the input: '{industry_name}'.
    Is this a valid industry, market, or business sector?
    
    Rules:
    1. If it is valid, reply EXACTLY with: YES
    2. If it is a typo or an invalid industry, reply EXACTLY with: NO| followed by 3 similar or related valid industries separated by commas.
    3. If the input is complete gibberish, reply EXACTLY with: NO|Technology, Healthcare, Finance
    
    Examples:
    Input: 'artifical inteligence' -> NO|Artificial Intelligence, Software, Information Technology
    Input: 'Electric Vehicles' -> YES
    Input: 'helo' -> NO|Healthcare, Hospitality, Telecommunications
    """
    
    try:
        client = OpenAI(api_key=user_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3 # Lower temperature keeps the output strictly formatted
        )
        answer = response.choices[0].message.content.strip()
        
        if answer.startswith("YES"):
            return True, None
        elif answer.startswith("NO|"):
            # Split the string at the '|' to extract the suggestions
            suggestions = answer.split("|")[1]
            return False, suggestions
        else:
            return False, "Technology, Finance, Healthcare" # Fallback
            
    except Exception as e:
        st.error(f"Validation API Error: {str(e)}")
        return False, None

# --- 3. WIKIPEDIA DATA RETRIEVAL ---
def get_market_data(industry_name):
    try:
        search_results = wikipedia.search(industry_name, results=5)
        urls = []
        combined_text = ""
        
        for title in search_results:
            try:
                page = wikipedia.page(title, auto_suggest=False)
                urls.append(page.url)
                combined_text += f"\nSource: {page.title}\n{page.summary}\n"
            except:
                continue
                
        return urls, combined_text
    except Exception as e:
        st.error(f"Wikipedia Error: {str(e)}")
        return [], ""

# --- 4. REPORT GENERATION ENGINE ---
def generate_report(context, user_key):
    prompt = f"""
    You are a professional Business Analyst. 
    Write a market research report based ONLY on the following Wikipedia data:
    
    {context}
    
    The report must be less than 500 words and follow a professional structure 
    (Executive Summary, Industry Trends, Challenges).
    """
    
    try:
        client = OpenAI(api_key=user_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": "You are a business analyst."},
                      {"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"Report Generation API Error: {str(e)}")
        return None

# --- 5. MAIN APPLICATION INTERFACE ---
st.title("📊 Market Research Assistant")
st.write("Retrieve industry insights and generate professional reports instantly.")

industry = st.text_input("Enter the Industry you want to research:", placeholder="e.g., Electric Vehicles")

if st.button("Generate Market Report"):
    if not industry:
        st.error("Please provide an industry name.")
    elif not api_key:
        st.warning(f"Please enter your {provider} API key in the sidebar.")
    else:
        with st.spinner("Validating industry with AI..."):
            # Use the new function that returns two variables
            is_valid, suggestions = validate_and_suggest_industry(industry, api_key)
            
        if not is_valid:
            # Display the rejection and the smart suggestions
            st.error(f"'{industry}' is not recognized as a valid industry or contains a typo.")
            if suggestions:
                st.info(f"💡 **Did you mean one of these?** {suggestions}")
        else:
            with st.spinner("Fetching Wikipedia data..."):
                urls, context_text = get_market_data(industry)
                
            if urls:
                st.success(f"Found {len(urls)} relevant sources.")
                st.subheader("🔗 Research Sources")
                for url in urls:
                    st.write(f"- {url}")
                
                with st.spinner("Analyzing data and writing report..."):
                    report = generate_report(context_text, api_key)
                
                if report:
                    st.markdown("---")
                    st.subheader("📝 Final Industry Report")
                    st.markdown(report)
                    
                    word_count = len(report.split())
                    st.caption(f"Word count: {word_count} words | Model used: {provider}")

                    try:
                        # --- PDF GENERATION ---
                        pdf = FPDF()
                        pdf.add_page()
                        pdf.set_font("Arial", 'B', 16)
                        pdf.cell(200, 10, txt="Market Research Report", ln=True, align='C')
                        
                        pdf.set_font("Arial", size=10)
                        pdf.cell(200, 10, txt=f"Industry: {industry}", ln=True)
                        pdf.cell(200, 10, txt=f"LLM Used: OpenAI (gpt-4o-mini)", ln=True)
                        pdf.ln(10)
                        
                        pdf.set_font("Arial", size=12)
                        pdf.multi_cell(0, 10, txt=report.encode('latin-1', 'ignore').decode('latin-1'))
                        
                        pdf_output = bytes(pdf.output())
                        st.download_button(
                            label="📥 Download Report as PDF",
                            data=pdf_output,
                            file_name=f"{industry}_Market_Report.pdf",
                            mime="application/pdf"
                        )
                    except Exception as e:
                        st.error(f"Failed to generate PDF: {str(e)}")
            else:
                st.error("Could not find enough Wikipedia data for this industry.")