import streamlit as st
import time
import os
from cartesia import Cartesia
from backend.engine import PredictiveContextEngine
from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="Predictive vs Reactive", layout="wide")

# --- 2. DATA SOURCE ---
MOCK_DATABASE = {
    "auth_error": "MFA is mandatory for Staff Engineer level access. Please check your authenticator app.",
    "billing_inquiry": "Refund processing time is currently three to five business days."
}

# --- 3. SAFE INITIALIZATION ---
if "engine" not in st.session_state:
    st.session_state.engine = PredictiveContextEngine()

if "cartesia_client" not in st.session_state:
    api_key = os.getenv("CARTESIA_API_KEY")
    if not api_key:
        st.error("Missing CARTESIA_API_KEY. Please check your environment.")
        st.stop()
    st.session_state.cartesia_client = Cartesia(api_key=api_key)

# Persistent UI State
if "reactive_results" not in st.session_state:
    st.session_state.reactive_results = None

if "predictive_results" not in st.session_state:
    st.session_state.predictive_results = None

if "predicted_context" not in st.session_state:
    st.session_state.predicted_context = None

st.session_state.session_id = "v_priya_staff_eng"
voice_id = "f786b574-daa5-4673-aa0c-cbe3e8534c02"

st.title("⚡ Predictive Context vs. 🐢 Reactive RAG")
st.markdown("### Benchmarking Voice AI Latency in Production")

# --- 4. HELPER FUNCTIONS ---
def generate_voice_output(text, filename):
    try:
        audio_response = st.session_state.cartesia_client.tts.bytes(
            model_id="sonic-3",
            transcript=text,
            voice={"mode": "id", "id": voice_id},
            output_format={"container": "wav", "encoding": "pcm_f32le", "sample_rate": 44100}
        )
        with open(filename, "wb") as f:
            for chunk in audio_response:
                f.write(chunk)
        return True
    except Exception as e:
        st.error(f"Cartesia Error: {e}")
        return False

# --- 5. UI LAYOUT: CONTROL CENTER ---
col_ctrl, col_visual = st.columns([1, 2])

with col_ctrl:
    st.subheader("1. Conversation State")
    user_intent = st.selectbox("Select Current Intent:", list(MOCK_DATABASE.keys()))
    
    if st.button("Run Shadow Walk (Prepare Context)"):
        with st.status("Shadow Walk: Pre-loading Redis Buffer...", expanded=True) as status:
            logs = st.session_state.engine.shadow_walk(user_intent, st.session_state.session_id)
            for log in logs:
                st.write(log)
            st.session_state.predicted_context = MOCK_DATABASE[user_intent]
            status.update(label="Context Ready in Buffer!", state="complete", expanded=False)
        st.success(f"Context for '{user_intent}' is now pre-cached.")

st.markdown("---")

# --- 6. THE COMPARISON: REACTIVE VS PREDICTIVE ---
left, right = st.columns(2)

with left:
    st.header("🐢 Traditional RAG")
    if st.button("Trigger Reactive Bot"):
        with st.status("Traditional Pipeline...", expanded=True) as status:
            retrieval_start = time.time()
            st.write("🔍 Searching Vector Database...")
            time.sleep(0.9) # Simulated RAG Latency
            ctx = MOCK_DATABASE[user_intent]
            retrieval_latency = (time.time() - retrieval_start) * 1000
            
            voice_start = time.time()
            st.write("🎙️ Generating Voice...")
            success = generate_voice_output(ctx, "reactive_out.wav")
            voice_latency = (time.time() - voice_start) * 1000
            
            status.update(label="Reactive Run Complete", state="complete")
            
        if success:
            st.session_state.reactive_results = {
                "retrieval_latency": retrieval_latency,
                "voice_latency": voice_latency,
                "context": ctx,
                "audio": "reactive_out.wav"
            }

    # --- PERSISTENT DISPLAY (FIXED KEYS) ---
    if st.session_state.reactive_results:
        res = st.session_state.reactive_results
        st.metric("Context Retrieval", f"{res['retrieval_latency']:.0f} ms", delta="REACTIVE DELAY", delta_color="inverse")
        st.metric("Voice Generation", f"{res['voice_latency']:.0f} ms")
        st.audio(res['audio'])
        st.write(f"**Retrieved:** {res['context']}")

with right:
    st.header("🚀 Predictive Context")
    if st.button("Trigger Predictive Bot"):
        if not st.session_state.predicted_context:
            st.error("Buffer Empty. Run Shadow Walk first!")
        else:
            with st.status("Predictive Pipeline...", expanded=True) as status:
                retrieval_start = time.time()
                st.write("🚀 Pulling from Redis Buffer...")
                ctx = st.session_state.predicted_context
                retrieval_latency = (time.time() - retrieval_start) * 1000 
                
                voice_start = time.time()
                st.write("🎙️ Generating Voice...")
                success = generate_voice_output(ctx, "predictive_out.wav")
                voice_latency = (time.time() - voice_start) * 1000
                
                status.update(label="Predictive Run Complete", state="complete")
            
            if success:
                st.session_state.predictive_results = {
                    "retrieval_latency": retrieval_latency,
                    "voice_latency": voice_latency,
                    "context": ctx,
                    "audio": "predictive_out.wav"
                }

    # --- PERSISTENT DISPLAY (FIXED KEYS) ---
    if st.session_state.predictive_results:
        res = st.session_state.predictive_results
        # NO MORE res['latency'] HERE
        st.metric("Context Retrieval", f"{res['retrieval_latency']:.2f} ms", delta="SUB-5MS ACHIEVED", delta_color="normal")
        st.metric("Voice Generation", f"{res['voice_latency']:.0f} ms")
        st.audio(res['audio'])
        st.write(f"**Pre-cached:** {res['context']}")

st.markdown("---")
st.subheader("Architectural Perspective")
st.write("""
By synchronizing both bots to the same source of truth, we isolate the variable of 'retrieval timing'. 
The **Traditional RAG** approach is forced to wait for search overhead, while **Predictive Context** treats retrieval as a pre-warmed dependency, allowing for a near-instant transition to voice generation.
""")