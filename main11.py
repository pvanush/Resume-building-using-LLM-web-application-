import streamlit as st
from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from PyPDF2 import PdfReader
from docx import Document
import zipfile

# --- CONFIGURATION ---
load_dotenv()
os.environ["GOOGLE_API_KEY"] = os.getenv("gemini")

st.set_page_config(page_title="Portfolio Builder", page_icon="🤖", layout="wide")

# --- HELPER FUNCTIONS (DOCUMENT PARSING) ---
def extract_text_from_pdf(file):
    pdf_reader = PdfReader(file)
    text = ""
    for page in pdf_reader.pages:
        text += page.extract_text()
    return text

def extract_text_from_docx(file):
    doc = Document(file)
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    return text

# --- SIDEBAR ---
st.sidebar.title("🎨 Design Settings")
st.sidebar.markdown("Make your portfolio unique and personalized!")

design_style = st.sidebar.selectbox(
    "Choose a Vibe:",
    ["Minimalist & Clean", "Dark Mode & Neon (Cyberpunk)", "Professional Corporate", "Playful & Colorful"]
)

primary_color = st.sidebar.color_picker("Pick a Primary Accent Color:", "#4CAF50")

# --- MAIN UI ---
st.title("🤖 AI-Powered Portfolio Builder")
st.markdown("Upload your resume and let AI craft a stunning portfolio for you!")

# Step 1: File Upload
uploaded_file = st.file_uploader("Upload your resume (PDF or DOCX)", type=["pdf", "docx"])

if uploaded_file is not None:
    # Step 2: Extract text
    if uploaded_file.name.endswith(".pdf"):
        resume_text = extract_text_from_pdf(uploaded_file)
    elif uploaded_file.name.endswith(".docx"):
        resume_text = extract_text_from_docx(uploaded_file)
    else:
        st.error("Unsupported file format. Please upload a PDF or DOCX file.")
        st.stop()
    
    st.success("✅ Resume processed! Ready to build.")

    # Step 3: Generating Button
    if st.button("🚀 Generate Website"):
        with st.spinner("⏳ AI is analyzing your resume and writing code..."):

            # --- LANGCHAIN LOGIC ---
            llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7)
            
            # --- CRITICAL FIX IN TEMPLATE BELOW ---
            # I added instructions to strictly link "style.css" and "script.js"
            template = """
            You are an expert frontend developer.
            Task: Create a personal portfolio website based on the user's resume and design preferences.
            
            RESUME DATA:
            {resume_text}
            
            DESIGN PREFERENCES:
            - Style: {style}
            - Accent Color: {color}
            
            INSTRUCTIONS:
            1. Analyze the resume to extract Name, Skills, Experience, Projects, and Education.
            2. Write clean HTML, CSS, and JavaScript.
            3. IMPORTANT: Inside the HTML <head>, you MUST include this line: <link rel="stylesheet" href="style.css">
            4. IMPORTANT: Before the closing </body> tag, you MUST include this line: <script src="script.js"></script>
            5. STRICTLY output the code in the following format so my parser can read it:

            ---html---
            [Put the full HTML code here, including <head> and <body>]
            ---html---

            ---css---
            [Put the full CSS code here]
            ---css---

            ---js---
            [Put the full JavaScript code here]
            ---js---
            """
            
            prompt = PromptTemplate(
                input_variables=["resume_text", "style", "color"],
                template=template
            )

            # Chain Execution
            chain = prompt | llm
            response = chain.invoke({
                "resume_text": resume_text,
                "style": design_style,
                "color": primary_color
            })

            # --- PARSING & SAVING ---
            try:
                # Splitting logic
                htmlcode = response.content.split("---html---")[1].strip()
                csscode = response.content.split("---css---")[1].strip()
                jscode = response.content.split("---js---")[1].strip()

                # Saving Files
                with open("index.html", "w", encoding="utf-8") as f:
                    f.write(htmlcode)
                with open("style.css", "w", encoding="utf-8") as f:
                    f.write(csscode)
                with open("script.js", "w", encoding="utf-8") as f:
                    f.write(jscode)

                # --- PREVIEW SECTION ---
                st.subheader("🌐 Website Preview")
                # Inject CSS/JS into HTML for preview (Streamlit needs this injection to show it live)
                full_preview = f"<style>{csscode}</style>{htmlcode}<script>{jscode}</script>"
                st.components.v1.html(full_preview, height=600, scrolling=True)

                # --- ZIP EXPORT ---
                zip_filename = "portfolio_website.zip"
                
                with zipfile.ZipFile(zip_filename, 'w') as zf:
                    zf.write("index.html")
                    zf.write("style.css")
                    zf.write("script.js")

                # Download button
                with open(zip_filename, "rb") as f:
                    st.download_button(
                        label="Download Website (.zip)",
                        data=f,
                        file_name=zip_filename,
                        mime="application/zip"
                    )
                
                st.balloons()

            except IndexError:
                st.error("The AI generated an incomplete response. Please try again.")
            except Exception as e:
                st.error(f"An error occurred: {e}")