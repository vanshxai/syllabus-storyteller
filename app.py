import streamlit as st
import google.generativeai as genai
import json
import io
import time
import PyPDF2  # <-- added for PDF text extraction

# --- Page Configuration ---
st.set_page_config(
    page_title="Syllabus Storyteller",
    page_icon="🎬",
    layout="wide"
)

# --- State Management ---
if "api_key" not in st.session_state:
    st.session_state.api_key = ""
if "syllabus_json" not in st.session_state:
    st.session_state.syllabus_json = None
if "selected_chapter" not in st.session_state:
    st.session_state.selected_chapter = ""
if "selected_topic_index" not in st.session_state:
    st.session_state.selected_topic_index = 0
if "explanation" not in st.session_state:
    st.session_state.explanation = ""
if "processing" not in st.session_state:
    st.session_state.processing = False
if "uploaded_file_contents" not in st.session_state:
    st.session_state.uploaded_file_contents = None

# --- Gemini API Functions ---
def get_model(api_key):
    """Initializes and returns the Gemini Pro model."""
    try:
        genai.configure(api_key=api_key)
        return genai.GenerativeModel('gemini-1.5-pro-latest')
    except Exception as e:
        st.error(f"Error configuring Gemini API: {e}")
        return None

def extract_text_from_pdf(pdf_bytes):
    """Extracts all text from the PDF using PyPDF2."""
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
        return None

def parse_syllabus_from_pdf(api_key, pdf_bytes):
    """
    Extracts text from the PDF locally and asks Gemini to parse syllabus structure.
    """
    model = get_model(api_key)
    if not model:
        return None

    text_content = extract_text_from_pdf(pdf_bytes)
    if not text_content:
        return None

    try:
        prompt = f"""
        The following text is from a syllabus document. 
        Identify all chapters and their topics. 
        Return the result as a single clean JSON object with:
        - Chapter titles as keys
        - A list of topic strings as values for each chapter
        Do not include any extra commentary outside the JSON object.
        
        Syllabus Text:
        {text_content}
        """

        response = model.generate_content(prompt)
        cleaned_response = response.text.strip().replace("```json", "").replace("```", "").strip()

        return json.loads(cleaned_response)

    except Exception as e:
        st.error(f"Error parsing syllabus: {e}")
        return None

def get_movie_analogy_explanation(api_key, topic, movie):
    model = get_model(api_key)
    if not model:
        return "Error: Could not initialize Gemini model."

    try:
        prompt = f"""
        Please explain the concept of '{topic}' in a clear, engaging, and easy-to-understand way.
        Use analogies from the movie '{movie}' to make the explanation memorable and fun.
        Structure your explanation with a main heading for the topic, followed by the explanation. Use markdown for formatting.
        """
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"An error occurred during explanation generation: {e}"

# --- UI Rendering ---
st.title("🎬 Syllabus Storyteller")
st.markdown("Learn any subject through the lens of your favorite movie. Just upload your syllabus, name a movie, and let the magic happen!")

with st.sidebar:
    st.header("Settings")
    st.session_state.api_key = st.text_input("Enter your Gemini API Key", type="password")
    st.header("Your Syllabus")
    uploaded_file = st.file_uploader("Upload your syllabus (PDF)", type="pdf")
    favorite_movie = st.text_input("Enter your favorite movie")

    if st.button("Analyze Syllabus", disabled=st.session_state.processing):
        if not st.session_state.api_key:
            st.warning("Please enter your Gemini API Key.")
        elif not uploaded_file:
            st.warning("Please upload a syllabus PDF.")
        elif not favorite_movie:
            st.warning("Please enter your favorite movie.")
        else:
            with st.spinner("Reading your syllabus and grabbing popcorn..."):
                st.session_state.processing = True
                st.session_state.uploaded_file_contents = uploaded_file.getvalue()

                syllabus_data = parse_syllabus_from_pdf(st.session_state.api_key, st.session_state.uploaded_file_contents)
                if syllabus_data:
                    st.session_state.syllabus_json = syllabus_data
                    st.session_state.selected_chapter = list(syllabus_data.keys())[0]
                    st.session_state.selected_topic_index = 0
                    st.session_state.explanation = ""
                else:
                    st.error("Failed to parse the syllabus. Please check the PDF or your API key.")

                st.session_state.processing = False

if st.session_state.syllabus_json:
    st.header("Choose Your Topic")
    chapters = list(st.session_state.syllabus_json.keys())
    st.session_state.selected_chapter = st.selectbox(
        "Chapter",
        options=chapters,
        index=chapters.index(st.session_state.selected_chapter)
    )
    topics = st.session_state.syllabus_json[st.session_state.selected_chapter]
    selected_topic = st.selectbox(
        "Topic",
        options=topics,
        index=st.session_state.selected_topic_index
    )

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Explain This Topic", type="primary", disabled=st.session_state.processing):
            with st.spinner("Generating your movie-based explanation..."):
                st.session_state.processing = True
                st.session_state.explanation = get_movie_analogy_explanation(
                    st.session_state.api_key, selected_topic, favorite_movie
                )
                st.session_state.processing = False

    with col2:
        if st.session_state.selected_topic_index < len(topics) - 1:
            if st.button("Next Topic ➡️", disabled=st.session_state.processing):
                st.session_state.selected_topic_index += 1
                st.session_state.explanation = ""
                st.experimental_rerun()

    st.markdown("---")
    if st.session_state.explanation:
        st.header("Lights, Camera, Action!")
        st.markdown(st.session_state.explanation)
else:
    st.info("Please upload your syllabus and enter your favorite movie in the sidebar to get started.")
