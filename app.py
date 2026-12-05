
import streamlit as st
import hashlib
import uuid
from datetime import date

from ai_agent import (
    ask_ai,
    generate_response,
    extract_leave_details
)

from voice import speech_to_text, text_to_speech

from college_api import (
    login,
    get_attendance,
    get_timetable,
    get_profile,
    get_subjects,
    get_academics,
    get_calendar,
    get_requests,
    create_request,
    get_placement_drives,
    get_my_placements,
    get_teacher_classes,
    get_teacher_requests
)

st.set_page_config(
    page_title="KIT AI Voice Assistant",
    page_icon="🎓",
    layout="wide"
)

# Session State
defaults = {
    "messages": [],
    "token": None,
    "user": None,
    "audio_version": 0,
    "pending_leave": None,
    "leave_key": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def clear_conversation():
    st.session_state.messages = []
    st.session_state.pending_leave = None
    st.session_state.leave_key = None
    st.session_state.pop("last_audio", None)
    st.session_state.audio_version += 1


# Page Header
st.title("🎓 KIT AI Voice Assistant")
st.caption("Your Intelligent College Companion")


# Sidebar
with st.sidebar:
    st.header("KIT AI Assistant")

    if not st.session_state.token:
        st.subheader("Student / Teacher Login")

        with st.form("login_form"):
            username = st.text_input("Login ID")
            password = st.text_input(
                "Password", type="password"
            )

            submitted = st.form_submit_button("Login")

        if submitted:
            try:
                result = login(
                    username.strip(),
                    password
                )

                st.session_state.token = result["access_token"]
                st.session_state.user = result["user"]

                clear_conversation()
                st.rerun()

            except Exception:
                st.error(
                    "Login failed. Check your credentials."
                )

        st.info("You are browsing as a visitor.")

    else:
        st.success("Logged in successfully!")

        user = st.session_state.user

        st.write(
            user.get(
                "name",
                user.get("login_id", "User")
            )
        )

        st.caption(
            f"Role: {user.get('role', 'Not specified')}"
        )

        if st.button("Logout"):
            st.session_state.token = None
            st.session_state.user = None

            clear_conversation()
            st.rerun()

    voice_enabled = st.toggle(
        "Enable Voice Response",
        value=True
    )

    if st.button("Clear Conversation"):
        clear_conversation()
        st.rerun()

    st.divider()

    st.subheader("Available Services")
    st.markdown(
        """
        - College Information
        - Courses and Academics
        - Attendance
        - Class Timetable
        - Leave Application
        - Leave Request Status
        - Placement Opportunities
        - College Calendar
        - Teacher Services
        """
    )


# Generate Audio
def generate_audio(answer):
    if not voice_enabled:
        return None

    try:
        language = (
            "ta" if any(
                "\u0B80" <= char <= "\u0BFF"
                for char in answer
            ) else "en"
        )

        return text_to_speech(
            answer,
            language=language
        ).getvalue()

    except Exception:
        return None


# Process User Questions
def process_question(question):

    q = question.lower()
    token = st.session_state.token
    user = st.session_state.user or {}
    role = str(user.get("role", "")).lower()

    try:

        # Public Placement Information
        if "placement" in q and not any(
            word in q for word in [
                "my", "register", "registration"
            ]
        ):
            data = get_placement_drives()
            return generate_response(question, data)

        # Leave Application
        if (
            "leave" in q
            and any(
                word in q for word in [
                    "apply", "request leave",
                    "submit", "take leave",
                    "need leave", "want leave"
                ]
            )
        ):
            if not token:
                return "Please log in to apply for leave."

            if role == "teacher":
                return "Leave application is a student service."

            if "medical" in q or "sick" in q:
                return (
                    "Medical leave submission is not yet enabled. "
                    "Personal leave is currently supported."
                )

            if st.session_state.pending_leave:
                return (
                    "Please confirm or cancel your existing "
                    "leave draft before creating another."
                )

            details = extract_leave_details(question)

            if not details.get("from_date") or not details.get("reason"):
                return (
                    "Please provide your leave date and reason. "
                    "For example, apply leave on December 7 "
                    "due to a family function."
                )

            from_date = date.fromisoformat(
                details["from_date"]
            )

            to_date = date.fromisoformat(
                details.get("to_date")
                or details["from_date"]
            )

            if to_date < from_date:
                return "The end date cannot be before the start date."

            payload = {
                "type": "personal_leave",
                "from_date": from_date.isoformat(),
                "to_date": to_date.isoformat(),
                "half_day": details.get("half_day") is True,
                "reason": str(details["reason"]).strip()
            }

            if details.get("event_name"):
                payload["event_name"] = details["event_name"]

            st.session_state.pending_leave = payload
            st.session_state.leave_key = str(uuid.uuid4())

            return (
                "Your personal leave request has been prepared. "
                "Please review the details below and click "
                "Confirm and Submit to proceed."
            )

                        # Leave Status and Teacher Requests
        elif (
            "leave" in q
            or "request" in q
            or "on duty" in q
            or "on-duty" in q
        ):
            if not token:
                return "Please log in to view your requests."

            if role == "teacher":
                data = get_teacher_requests(token)
            else:
                data = get_requests(token)

            if not data:
                return "You have no requests at the moment."

            return generate_response(
                "Show the actual request details and status. "
                "Do not repeat the user's question.",
                data
            )

        # Student Attendance
        elif "attendance" in q or "வருகை" in q:
            if not token:
                return "Please log in to check your attendance."

            if role == "teacher":
                return (
                    "Please use the teacher classes service. "
                    "Class-specific attendance is not yet enabled."
                )

            data = get_attendance(token)

        # Timetable and Subjects
        elif "timetable" in q or "schedule" in q:
            if not token:
                return "Please log in to view your timetable."

            if role == "teacher":
                data = get_teacher_classes(token)
            else:
                data = get_timetable(token)

                if "subject" in q:
                    data = {
                        "timetable": data,
                        "subjects": get_subjects(token)
                    }

        # Student Profile
        elif "profile" in q:
            if not token:
                return "Please log in to view your profile."

            data = get_profile(token)

        # Subjects
        elif "subject" in q:
            if not token:
                return "Please log in to view your subjects."

            data = get_subjects(token)

        # Academics
        elif "academic" in q or "semester" in q:
            if not token:
                return "Please log in to view your academics."

            data = get_academics(token)

        # Calendar
        elif "calendar" in q or "holiday" in q:
            if not token:
                return "Please log in to view the college calendar."

            data = get_calendar(token)

        # Placement Registration Status
        elif "placement" in q:
            if not token:
                return "Please log in to view your placement details."

            if "register" in q and "status" not in q:
                return (
                    "Placement registration is not yet enabled. "
                    "You can view available placement drives."
                )

            data = get_my_placements(token)

        # Teacher Classes
        elif "class" in q and role == "teacher":
            if not token:
                return "Please log in as a teacher."

            data = get_teacher_classes(token)

        # General College Questions
        else:
            return ask_ai(question, token=token)

        return generate_response(question, data)

    except Exception:
        return (
            "Unable to retrieve the requested information. "
            "Please check your details and try again."
        )


# Display Chat History
for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if voice_enabled and message.get("audio"):
            st.audio(
                message["audio"],
                format="audio/mp3"
            )


# Voice Input
if st.button("🎤 New Recording"):
    st.session_state.audio_version += 1
    st.session_state.pop("last_audio", None)
    st.rerun()

audio = st.audio_input(
    "🎤 Ask using your voice",
    key=f"voice_input_{st.session_state.audio_version}"
)

question = st.chat_input(
    "Ask anything about KIT College..."
)


# Speech to Text
if audio is not None and not question:

    audio_bytes = audio.getvalue()

    audio_id = hashlib.sha256(
        audio_bytes
    ).hexdigest()

    if st.session_state.get("last_audio") != audio_id:

        st.session_state.last_audio = audio_id

        try:
            with st.spinner("Listening to your question..."):
                question = speech_to_text(audio)

            if question:
                question = question.strip()
            else:
                st.warning(
                    "No clear speech detected. Please record again."
                )

        except Exception:
            st.error(
                "Voice processing failed. "
                "Please record your question again."
            )


# Generate AI Response
if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):
            answer = process_question(question)

        st.markdown(answer)

        response_audio = generate_audio(answer)

        if response_audio:
            st.audio(
                response_audio,
                format="audio/mp3",
                autoplay=True
            )

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "audio": response_audio
    })


# Leave Confirmation
if st.session_state.pending_leave and st.session_state.token:

    details = st.session_state.pending_leave

    st.divider()
    st.subheader("📝 Confirm Leave Request")

    with st.container(border=True):

        st.write("**Leave Type:** Personal Leave")
        st.write(f"**From Date:** {details['from_date']}")
        st.write(f"**To Date:** {details['to_date']}")
        st.write(f"**Reason:** {details['reason']}")
        st.write(
            "**Duration:** "
            + ("Half Day" if details["half_day"] else "Full Day")
        )

        if details.get("event_name"):
            st.write(
                f"**Event:** {details['event_name']}"
            )

        st.warning(
            "Review these details before submitting."
        )

        col1, col2 = st.columns(2)

        with col1:
            confirm = st.button(
                "Confirm & Submit",
                type="primary",
                use_container_width=True
            )

        with col2:
            cancel = st.button(
                "Cancel Request",
                use_container_width=True
            )

        if confirm:
            try:
                with st.spinner("Submitting leave request..."):

                    result = create_request(
                        st.session_state.token,
                        details,
                        idempotency_key=st.session_state.leave_key
                    )

                message = (
                    "Your leave request has been submitted successfully. "
                    f"Request ID: {result.get('id', 'Not provided')}. "
                    f"Status: {result.get('status', 'Submitted')}."
                )

                st.success(message)

                response_audio = generate_audio(message)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": message,
                    "audio": response_audio
                })

                st.session_state.pending_leave = None
                st.session_state.leave_key = None

                if response_audio:
                    st.audio(
                        response_audio,
                        format="audio/mp3",
                        autoplay=True
                    )

            except Exception:
                st.error(
                    "Submission could not be confirmed. "
                    "Please check your request status before retrying."
                )

        if cancel:
            st.session_state.pending_leave = None
            st.session_state.leave_key = None
            st.rerun()
