
import streamlit as st
import base64
from io import BytesIO
from PIL import Image
from groq import Groq

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="AI Question Solver",
    page_icon="🤖",
    layout="centered"
)

TEXT_MODEL = "openai/gpt-oss-20b"
VISION_MODEL = "qwen/qwen3.8-27b"

# =====================================
# SESSION STATE
# =====================================

if "history" not in st.session_state:
    st.session_state.history = []

if "current_solution" not in st.session_state:
    st.session_state.current_solution = ""

if "selected_question" not in st.session_state:
    st.session_state.selected_question = ""

# =====================================
# API CONFIGURATION
# =====================================

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except Exception:
    API_KEY = ""

# =====================================
# RESPONSE STYLES
# =====================================

def get_style_prompt(style):

    styles = {
        "Detailed Step-by-Step":
            "Explain everything step by step with examples and clear details.",

        "Short & Concise":
            "Give short, accurate and easy-to-understand answers.",

        "Exam Cheat Sheet Style":
            "Give exam-ready answers with definitions, headings, "
            "important points, examples and conclusions."
    }

    return styles[style]


# =====================================
# GROQ RESPONSE FUNCTION
# =====================================

def generate_answer(prompt, image=None):

    if not API_KEY:
        raise ValueError("Groq API Key missing! Check secrets.toml.")

    try:
        client = Groq(api_key=API_KEY)

        # TEXT QUESTION
        if image is None:

            response = client.chat.completions.create(
                model=TEXT_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_completion_tokens=4096
            )

        # PHOTO QUESTION
        else:

            buffer = BytesIO()

            image_copy = image.convert("RGB")
            image_copy.thumbnail((1600, 1600))
            image_copy.save(
                buffer,
                format="JPEG",
                quality=85
            )

            image_base64 = base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

            image_url = (
                "data:image/jpeg;base64,"
                + image_base64
            )

            response = client.chat.completions.create(
                model=VISION_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_url
                                }
                            }
                        ]
                    }
                ],
                max_completion_tokens=4096
            )

        answer = response.choices[0].message.content

        if not answer:
            raise ValueError("Empty response from Groq.")

        return answer

    except Exception as e:
        raise RuntimeError(f"Groq API failed: {e}") from e


# =====================================
# SIDEBAR
# =====================================

with st.sidebar:

    st.title("🤖 AI Question Solver")

    st.image(
        "https://cdn-icons-png.flaticon.com/512/4712/4712035.png",
        width=90
    )

    st.header("Settings & History")

    response_style = st.selectbox(
        "Choose explanation style:",
        [
            "Detailed Step-by-Step",
            "Short & Concise",
            "Exam Cheat Sheet Style"
        ]
    )

    st.divider()

    st.subheader("📜 History Log")

    if not st.session_state.history:
        st.caption("No history yet!")

    else:

        for idx, item in enumerate(
            reversed(st.session_state.history)
        ):

            title = item["question"][:25]

            if st.button(
                f"📄 {title}",
                key=f"history_{idx}",
                use_container_width=True
            ):

                st.session_state.current_solution = item["solution"]
                st.session_state.selected_question = item["question"]

        if st.button(
            "🗑️ Clear History",
            use_container_width=True
        ):

            st.session_state.history = []
            st.session_state.current_solution = ""
            st.session_state.selected_question = ""
            st.rerun()

    st.divider()

    st.caption("Powered by Groq AI ⚡")


# =====================================
# MAIN PAGE
# =====================================

st.title("🤖 AI Text Question Solver")

st.markdown(
    "Solve your academic questions using Artificial Intelligence."
)

st.divider()

# =====================================
# QUESTION MODES
# =====================================

mode = st.radio(
    "Choose Question Mode:",
    ["📝 Text Question", "📸 Photo Scanner"],
    horizontal=True
)

style_instruction = get_style_prompt(response_style)

# =====================================
# TEXT QUESTION SOLVER
# =====================================

if mode == "📝 Text Question":

    st.subheader("📝 Enter Your Question")

    user_input = st.text_area(
        "Paste your question below:",
        height=200,
        placeholder="Type your question here..."
    )

    if st.button(
        "🚀 Solve Questions",
        use_container_width=True
    ):

        if not API_KEY:
            st.error("Groq API Key missing! Check secrets.toml.")

        elif not user_input.strip():
            st.warning("Please enter a question first.")

        else:

            prompt = f"""
            You are an expert academic tutor.

            Explanation Style:
            {style_instruction}

            Instructions:
            - Understand the question carefully.
            - Give accurate answers.
            - Use headings and examples where appropriate.
            - Explain in student-friendly language.

            Question:
            {user_input}
            """

            try:

                with st.spinner("🤖 AI is solving your question..."):

                    answer = generate_answer(prompt)

                st.session_state.current_solution = answer
                st.session_state.selected_question = user_input

                st.session_state.history.append({
                    "question": user_input,
                    "solution": answer,
                    "style": response_style,
                    "mode": "Text"
                })

                st.success("Answer generated successfully!")

            except Exception as e:
                st.error(f"AI Error: {e}")


# =====================================
# PHOTO QUESTION SCANNER
# =====================================

elif mode == "📸 Photo Scanner":

    st.subheader("📸 Upload Question Paper")

    uploaded_file = st.file_uploader(
        "Upload a question image:",
        type=["png", "jpg", "jpeg"]
    )

    if uploaded_file:

        try:
            image = Image.open(uploaded_file).convert("RGB")

            st.image(
                image,
                caption="Uploaded Question Image",
                use_container_width=True
            )

        except Exception:
            st.error("Invalid image file.")
            image = None

    else:
        image = None

    if st.button(
        "🔍 Scan & Solve",
        use_container_width=True
    ):

        if not API_KEY:
            st.error("Groq API Key missing! Check secrets.toml.")

        elif image is None:
            st.warning("Please upload an image first.")

        else:

            prompt = f"""
            You are an expert academic tutor.

            Read the uploaded question paper image carefully.

            First identify and understand all visible questions.
            Then solve them accurately.

            Explanation style:
            {style_instruction}

            Instructions:
            - Maintain question numbering.
            - Explain answers clearly.
            - Include examples where useful.
            - If any text is unclear, mention it.
            - Do not invent unreadable questions.
            """

            try:

                with st.spinner("📸 Scanning image and solving questions..."):

                    answer = generate_answer(prompt, image=image)

                st.session_state.current_solution = answer
                st.session_state.selected_question = "Uploaded Question Image"

                st.session_state.history.append({
                    "question": "Uploaded Question Image",
                    "solution": answer,
                    "style": response_style,
                    "mode": "Photo"
                })

                st.success("Image scanned and solved successfully!")

            except Exception as e:
                st.error(f"AI Error: {e}")


# =====================================
# DISPLAY SOLUTION
# =====================================

if st.session_state.current_solution:

    st.divider()

    st.subheader("📖 AI Generated Solution")

    st.markdown(
        st.session_state.current_solution
    )

    st.divider()

    st.subheader("📥 Export Solution")

    st.download_button(
        label="📄 Download Solution (.md)",
        data=st.session_state.current_solution,
        file_name="AI_Solution.md",
        mime="text/markdown",
        use_container_width=True
    )
