
import streamlit as st
from pypdf import PdfReader
from google import genai
from dotenv import load_dotenv
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from xml.sax.saxutils import escape
import os
import re

# ==========================================
# 1. LOAD API KEY
# ==========================================

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")


# ==========================================
# 2. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide"
)


# ==========================================
# 3. CUSTOM DESIGN
# ==========================================

st.title("🤖 AI Resume Analyzer")
st.subheader("Your Personal AI Career Assistant")

st.write(
    "Analyze your resume, identify skill gaps, "
    "improve your ATS compatibility and prepare for interviews."
)

st.divider()


# ==========================================
# 4. PDF REPORT GENERATION FUNCTION
# ==========================================

def create_pdf_report(analysis, score=None):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=25,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=15
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        spaceAfter=5
    )

    content = []

    content.append(
        Paragraph("AI RESUME ANALYSIS REPORT", title_style)
    )

    content.append(
        Paragraph(
            "Generated using Gemini AI",
            body_style
        )
    )

    content.append(Spacer(1, 15))

    if score is not None:

        content.append(
            Paragraph(
                f"Estimated ATS Match Score: {score}%",
                heading_style
            )
        )

        content.append(Spacer(1, 8))

    content.append(HRFlowable(
        width="100%",
        color=colors.HexColor("#B7C9E2")
    ))

    content.append(Spacer(1, 12))

    for line in analysis.splitlines():

        clean_line = line.strip()

        if not clean_line:
            content.append(Spacer(1, 5))
            continue

        if clean_line.startswith("#"):
            heading = clean_line.lstrip("#").strip()

            content.append(
                Paragraph(escape(heading), heading_style)
            )

        elif clean_line.startswith(("- ", "* ", "• ")):
            bullet_text = clean_line[2:].strip()

            content.append(
                Paragraph(
                    "&#8226; " + escape(bullet_text),
                    body_style
                )
            )

        else:
            content.append(
                Paragraph(
                    escape(clean_line),
                    body_style
                )
            )

    document.build(content)

    buffer.seek(0)

    return buffer.getvalue()


# ==========================================
# 5. GEMINI CONNECTION
# ==========================================

if api_key:

    try:
        client = genai.Client(api_key=api_key)

    except Exception as e:
        client = None
        st.error(f"Gemini connection error: {e}")

else:

    client = None
    st.error(
        "API key not found. Please check your .env file."
    )


# ==========================================
# 6. RESUME UPLOAD
# ==========================================

st.header("📄 1. Upload Your Resume")

uploaded_file = st.file_uploader(
    "Upload your resume in PDF format",
    type=["pdf"]
)

extracted_text = ""

if uploaded_file is not None:

    try:

        pdf_reader = PdfReader(
            BytesIO(uploaded_file.getvalue())
        )

        for page in pdf_reader.pages:

            extracted_text += page.extract_text() or ""

        if extracted_text.strip():

            st.success("Resume uploaded successfully!")

            with st.expander("View Extracted Resume Text"):

                st.text_area(
                    "Resume Content",
                    extracted_text,
                    height=250
                )

        else:

            st.warning(
                "No readable text found. "
                "Please upload a text-based PDF."
            )

    except Exception as e:

        st.error(f"PDF reading error: {e}")


# ==========================================
# 7. JOB DESCRIPTION
# ==========================================

st.divider()

st.header("💼 2. Job Description")

job_description = st.text_area(
    "Paste the job description here",
    height=220,
    placeholder="Paste the complete job description..."
)


# ==========================================
# 8. ANALYZE RESUME BUTTON
# ==========================================

st.divider()

if st.button(
    "🚀 Analyze My Resume",
    type="primary",
    use_container_width=True
):

    if client is None:

        st.error("Please configure your Gemini API key.")

    elif not extracted_text.strip():

        st.warning("Please upload a readable PDF resume.")

    elif not job_description.strip():

        st.warning("Please enter the job description.")

    else:

        # ==================================
        # 9. GEMINI PROMPT
        # ==================================

        prompt = f"""
You are an expert ATS Resume Analyzer and Career Assistant.

Compare the candidate's resume with the job description.

RESUME:
{extracted_text}

JOB DESCRIPTION:
{job_description}

IMPORTANT:
Your FIRST line must be exactly in this format:
ATS_SCORE: 80

Replace 80 with your estimated score from 0 to 100.

Calculate the score using:
- Skills match: 40 points
- Experience and projects relevance: 25 points
- Education match: 15 points
- Keywords match: 20 points

Then provide these sections:

# 1. ATS MATCH SCORE
Explain the estimated score and its breakdown.

# 2. RESUME SUMMARY
Write a professional candidate summary.

# 3. MATCHING SKILLS
List skills that match the job description.

# 4. MISSING SKILLS
List important job-related skills not found in the resume.

# 5. RESUME STRENGTHS
Explain the candidate's strengths.

# 6. AREAS FOR IMPROVEMENT
Give practical improvement suggestions.

# 7. ATS KEYWORDS
Suggest relevant keywords only if the candidate genuinely
has the skills or experience.

# 8. PROJECT RECOMMENDATIONS
Suggest relevant projects to improve the candidate's profile.

# 9. INTERVIEW QUESTIONS
Give five technical and five HR interview questions
with short sample answers.

# 10. CAREER RECOMMENDATIONS
Give a practical action plan for the candidate.

Use simple, clear and professional language.
Never invent qualifications, skills or work experience.
The score is an estimate, not an actual employer ATS score.
"""

        # ==================================
        # 10. GENERATE AI ANALYSIS
        # ==================================

        try:

            with st.spinner(
                "🤖 Gemini AI is analyzing your resume..."
            ):

                response = client.models.generate_content(
                    model="gemini-3.5-flash",
                    contents=prompt
                )

            analysis = response.text or ""

            if not analysis.strip():

                st.error(
                    "Gemini returned an empty response. "
                    "Please try again."
                )

            else:

                # ==================================
                # 11. EXTRACT ATS SCORE
                # ==================================

                score_match = re.search(
                    r"ATS_SCORE\s*:\s*(\d{1,3})",
                    analysis,
                    re.IGNORECASE
                )

                score = None

                if score_match:

                    score = int(score_match.group(1))

                    if not 0 <= score <= 100:
                        score = None

                # ==================================
                # 12. DISPLAY RESULTS
                # ==================================

                st.success(
                    "Resume analysis completed successfully!"
                )

                st.divider()

                st.header("📊 3. Resume Analysis Dashboard")

                if score is not None:

                    col1, col2 = st.columns(2)

                    with col1:

                        st.metric(
                            "Estimated ATS Match Score",
                            f"{score}%"
                        )

                    with col2:

                        st.write("ATS Score Progress")

                        st.progress(score / 100)

                else:

                    st.warning(
                        "ATS score could not be extracted. "
                        "See the detailed report below."
                    )

                st.caption(
                    "This is an AI-generated estimate, "
                    "not an actual employer ATS score."
                )

                st.divider()

                st.header("📋 4. Detailed Resume Analysis")

                st.markdown(analysis)

                # ==================================
                # 13. PDF DOWNLOAD
                # ==================================

                st.divider()

                st.header("📥 5. Download Your Report")

                try:

                    pdf_report = create_pdf_report(
                        analysis,
                        score
                    )

                    st.download_button(
                        label="📄 Download Professional PDF Report",
                        data=pdf_report,
                        file_name="AI_Resume_Analysis.pdf",
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True
                    )

                except Exception as pdf_error:

                    st.error(
                        f"PDF generation error: {pdf_error}"
                    )

        except Exception as e:

            error_message = str(e)

            if (
                "503" in error_message
                or "UNAVAILABLE" in error_message
            ):

                st.warning(
                    "Gemini servers are temporarily busy. "
                    "Please wait a few minutes and try again."
                )

            elif "429" in error_message:

                st.warning(
                    "Gemini API request limit reached. "
                    "Please wait before trying again."
                )

            elif "404" in error_message:

                st.error(
                    "Gemini model not found. "
                    "Check the model name available to your API key."
                )

            else:

                st.error(
                    f"Analysis error: {error_message}"
                )


# ==========================================
# 14. FOOTER
# ==========================================

st.divider()

st.caption(
    "AI Resume Analyzer | Python | Streamlit | "
    "Google Gemini AI | PyPDF | ReportLab"
)

st.caption(
    "Built as an AI and Machine Learning portfolio project."
)
