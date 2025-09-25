# # """
# # Streamlit prototype app with Gemini integration and mock fallback.

# # Features:
# #  - language selector + consent
# #  - eKYC (ID + selfie) with simple blur check
# #  - Vernacular Voice Co-Pilot (simulated via text input)
# #  - Credit Story Engine (CSE): calls Gemini to parse SMS -> structured JSON
# #  - Offer & KFS with EMI calculation + TTS playback (pyttsx3)
# #  - Repayment setup (UPI/NACH)
# #  - Offline-mode simulation: operations queued, retry simulation

# # How to use:
# #  - pip install -r requirements.txt
# #  - create .env with GEMINI_API_KEY (optional)
# #  - streamlit run app.py

# # Gemini integration:
# #  - The call_ai_api() function tries to invoke the Google Generative AI SDK.
# #  - If GEMINI_API_KEY is missing OR USE_MOCK_AI True, it uses local mock functions.
# # """

# # import os
# # import time
# # import json
# # import math
# # import random
# # import hashlib
# # from io import BytesIO

# # import streamlit as st
# # from PIL import Image
# # import numpy as np
# # import cv2
# # from dotenv import load_dotenv

# # # Try to import Google Gemini / GenAI SDK variants safely
# # GEMINI_SDK_AVAILABLE = False
# # GEMINI_CLIENT = None
# # try:
# #     # Two common import styles exist in the wild; attempt both.
# #     import google.generativeai as genai  # older / common wrapper alias
# #     genai_supported = True
# #     GEMINI_SDK_AVAILABLE = True
# #     GENAI_LIB = "google.generativeai"
# # except Exception:
# #     genai = None
# #     try:
# #         # newer package style (google genai)
# #         from google import genai as genai_client
# #         genai = genai_client
# #         GENAI_LIB = "google.genai"
# #         GEMINI_SDK_AVAILABLE = True
# #     except Exception:
# #         genai = None
# #         GENAI_LIB = None
# #         GEMINI_SDK_AVAILABLE = False

# # # Load env
# # load_dotenv()
# # GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")

# # # Toggle: keep mock behavior for safe demos. Set False to force network calls when GEMINI_API_KEY present.
# # USE_MOCK_AI = False if (GEMINI_API_KEY and GEMINI_SDK_AVAILABLE) else True

# # # If SDK available and KEY present, attempt to configure
# # if GEMINI_SDK_AVAILABLE and GEMINI_API_KEY:
# #     try:
# #         # Some SDKs expose configure()
# #         if GENAI_LIB == "google.generativeai":
# #             genai.configure(api_key=GEMINI_API_KEY)
# #         else:
# #             # new client-based style may pick key from env automatically or accept client initialization
# #             # we'll rely on genai.Client when used below
# #             os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY
# #     except Exception:
# #         # not fatal here; call_ai_api will handle fallbacks
# #         pass

# # # ------------------------
# # # Localization strings (small sample)
# # # ------------------------
# # LOCALES = {
# #     "en": {
# #         "welcome": "Welcome",
# #         "select_lang": "Choose language",
# #         "consent_text": "By continuing you allow the app to use camera, microphone and SMS for underwriting (simulated).",
# #         "continue": "Continue",
# #         "upload_id": "Upload ID (front)",
# #         "upload_selfie": "Upload Selfie",
# #         "perform_liveness": "Perform Liveness (simulate)",
# #         "blurry_warning": "Image looks blurry. Try again in bright light.",
# #         "kyc_passed": "KYC passed (simulated).",
# #         "income_input": "Tell me about your income (text or 'voice' simulate)",
# #         "paste_sms": "Paste consented financial SMS (one per line) — for Credit Story Engine",
# #         "explain_btn": "Ask AI to explain",
# #         "offer_btn": "Show offer",
# #         "accept_offer": "Accept Offer",
# #         "offline_toggle": "Simulate poor network (OFFLINE)",
# #         "queue_ops": "Queued operations",
# #         "process_queue": "Try sync queue (simulate retries)"
# #     },
# #     "hi": {
# #         "welcome": "नमस्ते",
# #         "select_lang": "भाषा चुनें",
# #         "consent_text": "जारी रखने पर यह ऐप कैमरा, माइक्रोफ़ोन और SMS तक पहुँच (नकल) करेगा।",
# #         "continue": "जारी रखें",
# #         "upload_id": "पहचान पत्र अपलोड करें (सामने)",
# #         "upload_selfie": "सेल्फी अपलोड करें",
# #         "perform_liveness": "लाइवनेस करें (सिमुलेट)",
# #         "blurry_warning": "इमेज धुंधली दिखती है। अच्छी रोशनी में प्रयास करें।",
# #         "kyc_passed": "KYC पास हुआ (नकल)।",
# #         "income_input": "अपनी आय बताइए (टेक्स्ट या 'वॉइस' सिमुलेट करें)",
# #         "paste_sms": "सहमति प्राप्त वित्तीय SMS चिपकाएँ (प्रति पंक्ति एक)",
# #         "explain_btn": "AI से समझाएँ",
# #         "offer_btn": "ऑफ़र दिखाएँ",
# #         "accept_offer": "ऑफ़र स्वीकार करें",
# #         "offline_toggle": "कमज़ोर नेटवर्क सिमुलेट करें (ऑफ़लाइन)",
# #         "queue_ops": "क्यू में ऑपरेशंस",
# #         "process_queue": "क्यू सिंक करें (रिट्राई सिमुलेट)"
# #     }
# # }

# # def t(key):
# #     lang = st.session_state.get("lang", "en")
# #     return LOCALES.get(lang, LOCALES["en"]).get(key, key)

# # # ------------------------
# # # Session state init
# # # ------------------------
# # def init_session_state():
# #     if "lang" not in st.session_state:
# #         st.session_state.lang = "en"
# #     if "consent" not in st.session_state:
# #         st.session_state.consent = False
# #     if "id_img" not in st.session_state:
# #         st.session_state.id_img = None
# #     if "selfie" not in st.session_state:
# #         st.session_state.selfie = None
# #     if "kyc_ok" not in st.session_state:
# #         st.session_state.kyc_ok = False
# #     if "sms_blob" not in st.session_state:
# #         st.session_state.sms_blob = ""
# #     if "cse_result" not in st.session_state:
# #         st.session_state.cse_result = None
# #     if "offer" not in st.session_state:
# #         st.session_state.offer = None
# #     if "offline" not in st.session_state:
# #         st.session_state.offline = False
# #     if "queue" not in st.session_state:
# #         st.session_state.queue = []
# #     if "ai_mode" not in st.session_state:
# #         st.session_state.ai_mode = "mock" if USE_MOCK_AI else "gemini"

# # init_session_state()

# # # ------------------------
# # # Simple image quality check
# # # ------------------------
# # def is_blurry_image(image_bytes, threshold=100.0):
# #     try:
# #         arr = np.frombuffer(image_bytes, np.uint8)
# #         img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
# #         if img is None:
# #             return True
# #         var = cv2.Laplacian(img, cv2.CV_64F).var()
# #         return var < threshold
# #     except Exception:
# #         return True

# # # ------------------------
# # # Mock Credit Story Engine (for demo)
# # # ------------------------
# # def mock_credit_story_engine(sms_text):
# #     lines = [l.strip() for l in sms_text.splitlines() if l.strip()]
# #     income_amt = 0.0
# #     income_count = 0
# #     obligations = 0.0
# #     obligations_count = 0

# #     import re
# #     amt_re = re.compile(r"₹\s*([0-9,]+(?:\.\d{1,2})?)|INR\s*([0-9,]+(?:\.\d{1,2})?)|Rs\.?\s*([0-9,]+(?:\.\d{1,2})?)", re.IGNORECASE)
# #     for L in lines:
# #         if any(k in L.lower() for k in ["credited", "salary", "received", "deposit"]):
# #             m = amt_re.search(L)
# #             if m:
# #                 raw = next(filter(None, m.groups()))
# #                 amt = float(raw.replace(",", ""))
# #                 income_amt += amt
# #                 income_count += 1
# #         if any(k in L.lower() for k in ["debited", "paid", "emi", "withdrawal"]):
# #             m = amt_re.search(L)
# #             if m:
# #                 raw = next(filter(None, m.groups()))
# #                 amt = float(raw.replace(",", ""))
# #                 obligations += amt
# #                 obligations_count += 1

# #     avg_income = (income_amt / income_count) if income_count else 0.0
# #     volatility = 1.0
# #     if income_count:
# #         volatility = max(0.0, 1.0 - (income_count / (income_count + len(set([l for l in lines])))))
# #         volatility = min(1.0, volatility + random.uniform(0, 0.2))
# #     result = {
# #         "income_count": income_count,
# #         "avg_income": round(avg_income, 2),
# #         "obligations": round(obligations, 2),
# #         "obligations_count": obligations_count,
# #         "volatility_score": round(volatility, 2),
# #         "narrative_en": f"Detected {income_count} incoming credits; avg ~₹{round(avg_income):,}. Fixed obligations ~₹{int(obligations)}."
# #     }
# #     return result

# # # ------------------------
# # # Gemini wrapper with graceful fallback
# # # ------------------------
# # def call_ai_api(prompt, mode="credit_story", locale="en"):
# #     """
# #     mode:
# #       - 'credit_story': expects sms-text prompt → return dict with fields
# #       - 'explain': returns readable explanation text
# #     Behavior:
# #       - If USE_MOCK_AI True -> return mock output
# #       - Else try to call Gemini via available SDK; return parsed JSON when mode='credit_story'
# #     """
# #     # MOCK fallback
# #     if USE_MOCK_AI or not GEMINI_API_KEY or not GEMINI_SDK_AVAILABLE:
# #         if mode == "credit_story":
# #             return mock_credit_story_engine(prompt)
# #         else:
# #             return {"text": f"(MOCK) I got: {prompt[:240]}..."}

# #     # Live Gemini call path
# #     try:
# #         # Two common SDK patterns exist; attempt both in order
# #         # Pattern A: google.generativeai (genai.GenerativeModel)
# #         try:
# #             if GENAI_LIB == "google.generativeai":
# #                 # older usage pattern
# #                 model = genai.GenerativeModel("gemini-1.5-flash")
# #                 if mode == "credit_story":
# #                     # ask for strict JSON
# #                     instruction = f"""
# # You are a credit underwriting assistant. Analyze the following SMS messages (one per line) and return STRICT JSON with keys:
# # - avg_income (float, INR monthly)
# # - obligations (float, INR monthly)
# # - obligations_count (int)
# # - volatility_score (float between 0 and 1)
# # - narrative_en (short 1-2 sentence English summary)

# # Messages:
# # {prompt}
# # """
# #                     resp = model.generate_content(instruction)
# #                     text = getattr(resp, "text", None) or str(resp)
# #                 else:
# #                     resp = model.generate_content(prompt)
# #                     text = getattr(resp, "text", None) or str(resp)

# #                 # try to parse JSON if credit_story
# #                 if mode == "credit_story":
# #                     # find first { ... } block in text
# #                     start = text.find("{")
# #                     end = text.rfind("}") + 1
# #                     if start != -1 and end != -1:
# #                         raw_json = text[start:end]
# #                         try:
# #                             parsed = json.loads(raw_json)
# #                             return parsed
# #                         except Exception:
# #                             # fallback: return raw text
# #                             return {"raw_text": text}
# #                     else:
# #                         return {"raw_text": text}

# #                 return {"text": text}

# #         except Exception as e_a:
# #             # try newer client-based approach
# #             pass

# #         # Pattern B: google.genai client
# #         try:
# #             # from google import genai (client-based pattern)
# #             client = genai.Client()  # expects env var or default auth
# #             # Build content payload
# #             if mode == "credit_story":
# #                 prompt_text = f"""
# # You are a credit underwriting assistant. Analyze the following SMS messages (one per line) and return STRICT JSON with keys:
# # - avg_income (float, INR monthly)
# # - obligations (float, INR monthly)
# # - obligations_count (int)
# # - volatility_score (float between 0 and 1)
# # - narrative_en (short 1-2 sentence English summary)

# # Messages:
# # {prompt}
# # """
# #                 result = client.models.generate_content(
# #                     model="gemini-1.5-flash",
# #                     contents=genai.Text(prompt_text)
# #                 )
# #                 text = getattr(result, "text", None) or str(result)
# #                 # parse JSON block
# #                 start = text.find("{")
# #                 end = text.rfind("}") + 1
# #                 if start != -1 and end != -1:
# #                     raw_json = text[start:end]
# #                     try:
# #                         parsed = json.loads(raw_json)
# #                         return parsed
# #                     except Exception:
# #                         return {"raw_text": text}
# #                 return {"raw_text": text}

# #             else:
# #                 result = client.models.generate_content(
# #                     model="gemini-1.5-flash",
# #                     contents=genai.Text(prompt)
# #                 )
# #                 return {"text": getattr(result, "text", None) or str(result)}

# #         except Exception as e_b:
# #             # If both approaches fail, return a fallback
# #             return {"error": "Gemini SDK call failed", "detail": str(e_b), "fallback": mock_credit_story_engine(prompt)}

# #     except Exception as e:
# #         return {"error": "Unexpected error in call_ai_api", "detail": str(e), "fallback": mock_credit_story_engine(prompt)}

# # # ------------------------
# # # EMI calculator
# # # ------------------------
# # def calculate_emi(principal, annual_rate, months):
# #     if months <= 0:
# #         return 0.0
# #     r = annual_rate / 12.0 / 100.0
# #     if r == 0:
# #         return principal / months
# #     numerator = principal * r * (1 + r) ** months
# #     denominator = (1 + r) ** months - 1
# #     return numerator / denominator

# # # ------------------------
# # # Queue (offline simulation)
# # # ------------------------
# # def enqueue_operation(op_type, payload):
# #     op = {
# #         "id": hashlib.sha256(f"{time.time()}-{random.random()}".encode()).hexdigest()[:10],
# #         "type": op_type,
# #         "payload": payload,
# #         "attempts": 0,
# #         "status": "queued"
# #     }
# #     st.session_state.queue.append(op)

# # def process_queue_simulation():
# #     if not st.session_state.queue:
# #         st.info("Queue is empty.")
# #         return
# #     progress = st.progress(0)
# #     total = len(st.session_state.queue)
# #     results = []
# #     for idx, op in enumerate(list(st.session_state.queue)):
# #         op["attempts"] += 1
# #         offline_penalty = 0.75 if st.session_state.offline else 0.15
# #         success_prob = max(0.05, 1.0 - offline_penalty - (0.05 * op["attempts"]))
# #         time.sleep(0.4)
# #         if random.random() < success_prob:
# #             op["status"] = "committed"
# #             results.append((op["id"], "committed"))
# #             st.session_state.queue.remove(op)
# #         else:
# #             op["status"] = "retrying"
# #             results.append((op["id"], "retrying"))
# #         progress.progress(int(((idx + 1) / total) * 100))
# #     st.success("Sync attempt finished.")
# #     return results

# # # ------------------------
# # # Streamlit UI
# # # ------------------------
# # st.set_page_config(page_title="Loan Underwriting Proto (Gemini)", layout="centered")
# # st.title("AI-Enabled Loan Underwriting — Prototype (Gemini)")

# # # Top controls
# # cols = st.columns([2, 3, 1])
# # with cols[0]:
# #     lang = st.selectbox(t("select_lang"), options=["en", "hi"], format_func=lambda k: LOCALES[k]["welcome"])
# #     st.session_state.lang = lang
# # with cols[2]:
# #     st.checkbox("Use Mock AI", value=USE_MOCK_AI, key="ai_mock_checkbox", on_change=lambda: None)

# # # Consent
# # if not st.session_state.consent:
# #     st.info(t("consent_text"))
# #     if st.button(t("continue")):
# #         st.session_state.consent = True
# #         st.rerun()
# # if not st.session_state.consent:
# #     st.stop()

# # st.header("Step 1 — eKYC (upload ID + selfie)")
# # id_file = st.file_uploader(t("upload_id"), type=["jpg", "jpeg", "png"])
# # if id_file:
# #     st.session_state.id_img = id_file.getvalue()
# #     st.image(id_file, caption="Uploaded ID (preview)", use_column_width=True)

# # selfie_file = st.file_uploader(t("upload_selfie"), type=["jpg", "jpeg", "png"], key="selfie_uploader")
# # if selfie_file:
# #     st.session_state.selfie = selfie_file.getvalue()
# #     st.image(selfie_file, caption="Selfie (preview)", use_column_width=True)

# # if st.button(t("perform_liveness")):
# #     if st.session_state.selfie is None:
# #         st.error("Upload selfie first.")
# #     elif is_blurry_image(st.session_state.selfie):
# #         st.warning(t("blurry_warning"))
# #     else:
# #         st.session_state.kyc_ok = True
# #         st.success(t("kyc_passed"))
# #         if st.session_state.id_img:
# #             h_id = hashlib.sha256(st.session_state.id_img).hexdigest()[:10]
# #             h_selfie = hashlib.sha256(st.session_state.selfie).hexdigest()[:10]
# #             enqueue_operation("kyc_upload", {"id_hash": h_id, "selfie_hash": h_selfie})

# # st.markdown("---")
# # st.header("Step 2 — Income capture & Credit Story Engine (CSE)")
# # income_text = st.text_input(t("income_input"), placeholder="e.g., I get salary ₹12,000 on 1st of month")
# # sms_box = st.text_area(t("paste_sms"), value=st.session_state.sms_blob, height=120)
# # if st.button(t("explain_btn")):
# #     st.session_state.sms_blob = sms_box
# #     with st.spinner("Analyzing SMS / income with Gemini..."):
# #         cse_out = call_ai_api(sms_box, mode="credit_story", locale=st.session_state.lang)
# #     st.session_state.cse_result = cse_out
# #     st.json(cse_out)
# #     enqueue_operation("cse_features", cse_out)

# # if st.session_state.cse_result:
# #     st.subheader("Latest CSE result")
# #     st.json(st.session_state.cse_result)

# # st.markdown("---")
# # st.header("Step 3 — Offer & KFS")
# # principal = st.number_input("Desired loan amount (₹)", min_value=1000, max_value=100000, value=12000, step=500)
# # tenure = st.selectbox("Tenure (months)", options=[3,6,9,12,18])
# # apr = st.slider("Annual Rate (APR %)", 5.0, 30.0, 18.0, step=0.5)

# # if st.button(t("offer_btn")):
# #     emi = calculate_emi(principal, apr, tenure)
# #     fees = max(0.01 * principal, 100)
# #     offer = {
# #         "principal": principal,
# #         "tenure": tenure,
# #         "apr": apr,
# #         "emi": round(emi, 2),
# #         "fees": round(fees, 2),
# #         "total_payable": round(emi * tenure + fees, 2)
# #     }
# #     st.session_state.offer = offer
# #     st.success("Offer computed.")
# #     st.json(offer)
# #     enqueue_operation("offer_shown", offer)

# # if st.session_state.offer:
# #     o = st.session_state.offer
# #     st.markdown(f"**Loan:** ₹{o['principal']:,} • **Tenure:** {o['tenure']}m • **EMI:** ₹{o['emi']:,}\n\nFees: ₹{o['fees']:,} • APR: {o['apr']}%")
# #     kfs_text = f"This is an example Key Facts Statement. Loan ₹{o['principal']} for {o['tenure']} months. EMI ₹{o['emi']:,} at APR {o['apr']}%. Fees ₹{o['fees']:,}."
# #     st.write("KFS (plain):")
# #     st.write(kfs_text)
# #     if st.button("Play KFS audio (TTS)"):
# #         try:
# #             import pyttsx3
# #             engine = pyttsx3.init()
# #             tmp_path = "/tmp/kfs_audio_demo.mp3"
# #             engine.save_to_file(kfs_text, tmp_path)
# #             engine.runAndWait()
# #             with open(tmp_path, "rb") as f:
# #                 st.audio(f.read(), format="audio/mp3")
# #         except Exception:
# #             st.warning("TTS not available in this environment. Showing text instead.")
# #             st.write(kfs_text)

# #     if st.button(t("accept_offer")):
# #         enqueue_operation("accept_offer", {"offer": o})
# #         st.success("Offer accepted; set up repayment now.")

# # st.markdown("---")
# # st.header("Step 4 — Repayment setup")
# # rp = st.selectbox("Choose auto-debit method", options=["UPI AutoPay", "NACH", "Manual"])
# # if st.button("Authorize Repayment"):
# #     enqueue_operation("repayment_setup", {"method": rp})
# #     st.success("Repayment setup requested (simulated).")

# # st.markdown("---")
# # st.header("Offline / Sync Simulation")
# # st.checkbox(t("offline_toggle"), value=st.session_state.offline, key="offline_checkbox", on_change=lambda: st.session_state.__setitem__("offline", not st.session_state.offline))
# # st.write(f"Offline mode = {st.session_state.offline}")
# # st.subheader(t("queue_ops"))
# # if st.session_state.queue:
# #     for op in st.session_state.queue:
# #         st.write(f"- {op['id']} | {op['type']} | attempts: {op['attempts']} | status: {op['status']}")
# # else:
# #     st.info("Queue empty")

# # if st.button(t("process_queue")):
# #     results = process_queue_simulation()
# #     if results:
# #         st.write("Results (id, status):")
# #         st.write(results)

# # st.markdown("---")
# # st.write("Demo tips: paste sample SMS like:\n\nSalary credited ₹15,000 on 01-09-2025\nYour EMI of ₹2,500 was debited on 05-09-2025")




# # """
# # LoanFlow AI - Next Generation Smart Lending Platform
# # Features:
# # - Multi-language support with voice interaction
# # - AI-powered credit analysis and chat assistance
# # - Speech-to-text and text-to-speech capabilities
# # - Modern glassmorphism UI with smooth animations
# # - Offline functionality with smart queuing
# # - Real-time voice conversations with AI
# # - Advanced financial analytics and EMI calculations
# # """

# # import os
# # import time
# # import json
# # import math
# # import random
# # import hashlib
# # import base64
# # from io import BytesIO
# # from datetime import datetime, timedelta
# # import asyncio
# # import threading

# # import streamlit as st
# # from streamlit_option_menu import option_menu
# # from PIL import Image
# # import numpy as np
# # import cv2
# # from dotenv import load_dotenv

# # # Audio processing imports with graceful fallback
# # try:
# #     import speech_recognition as sr
# #     import pydub
# #     from pydub import AudioSegment
# #     import pyttsx3
# #     SPEECH_ENABLED = True
# # except ImportError:
# #     SPEECH_ENABLED = False

# # # Load environment variables
# # load_dotenv()
# # GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")

# # # Gemini Flash 2.0 Integration
# # GENAI_AVAILABLE = False
# # try:
# #     import google.generativeai as genai
# #     if GEMINI_API_KEY:
# #         genai.configure(api_key=GEMINI_API_KEY)
# #         GENAI_AVAILABLE = True
# # except ImportError:
# #     pass

# # USE_MOCK_AI = not (GEMINI_API_KEY and GENAI_AVAILABLE)

# # # Page configuration
# # st.set_page_config(
# #     page_title="LoanFlow AI - Smart Lending Platform",
# #     page_icon="🚀",
# #     layout="centered",
# #     initial_sidebar_state="collapsed"
# # )

# # # Enhanced CSS with modern glassmorphism design
# # st.markdown("""
# # <style>
# #     @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
# #     * {
# #         font-family: 'Inter', sans-serif;
# #     }
    
# #     .stApp {
# #         background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
# #         min-height: 100vh;
# #     }
    
# #     .block-container {
# #         max-width: 480px;
# #         padding: 1rem;
# #         background: rgba(255, 255, 255, 0.05);
# #         backdrop-filter: blur(20px);
# #         border-radius: 24px;
# #         border: 1px solid rgba(255, 255, 255, 0.1);
# #         box-shadow: 0 20px 60px rgba(0, 0, 0, 0.1);
# #         margin-top: 2rem;
# #     }
    
# #     .main-header {
# #         background: linear-gradient(135deg, rgba(255,255,255,0.25) 0%, rgba(255,255,255,0.1) 100%);
# #         margin: -1rem -1rem 2rem -1rem;
# #         padding: 2.5rem 1.5rem;
# #         border-radius: 24px 24px 0 0;
# #         text-align: center;
# #         color: white;
# #         position: relative;
# #         overflow: hidden;
# #         backdrop-filter: blur(20px);
# #         border: 1px solid rgba(255, 255, 255, 0.2);
# #     }
    
# #     .main-header::before {
# #         content: '';
# #         position: absolute;
# #         top: -50%;
# #         left: -50%;
# #         width: 200%;
# #         height: 200%;
# #         background: conic-gradient(from 0deg, transparent, rgba(255,255,255,0.1), transparent);
# #         animation: rotate 10s linear infinite;
# #     }
    
# #     @keyframes rotate {
# #         0% { transform: rotate(0deg); }
# #         100% { transform: rotate(360deg); }
# #     }
    
# #     .app-title {
# #         font-size: 2.2rem;
# #         font-weight: 800;
# #         margin-bottom: 0.5rem;
# #         position: relative;
# #         z-index: 2;
# #         text-shadow: 0 2px 20px rgba(0,0,0,0.2);
# #     }
    
# #     .app-subtitle {
# #         font-size: 1rem;
# #         opacity: 0.9;
# #         position: relative;
# #         z-index: 2;
# #         font-weight: 500;
# #     }
    
# #     .glass-card {
# #         background: rgba(255, 255, 255, 0.95);
# #         backdrop-filter: blur(20px);
# #         border: 1px solid rgba(255, 255, 255, 0.3);
# #         border-radius: 20px;
# #         padding: 2rem;
# #         margin-bottom: 1.5rem;
# #         box-shadow: 0 12px 40px rgba(0, 0, 0, 0.1);
# #         transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
# #         position: relative;
# #         overflow: hidden;
# #     }
    
# #     .glass-card::before {
# #         content: '';
# #         position: absolute;
# #         top: 0;
# #         left: 0;
# #         right: 0;
# #         height: 1px;
# #         background: linear-gradient(90deg, transparent, rgba(255,255,255,0.8), transparent);
# #     }
    
# #     .glass-card:hover {
# #         transform: translateY(-4px);
# #         box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
# #     }
    
# #     .voice-controls {
# #         display: flex;
# #         justify-content: center;
# #         gap: 1rem;
# #         margin: 2rem 0;
# #     }
    
# #     .voice-button {
# #         background: linear-gradient(135deg, #ff6b6b, #feca57);
# #         border: none;
# #         border-radius: 50%;
# #         width: 70px;
# #         height: 70px;
# #         display: flex;
# #         align-items: center;
# #         justify-content: center;
# #         cursor: pointer;
# #         transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
# #         box-shadow: 0 8px 25px rgba(255, 107, 107, 0.4);
# #         font-size: 1.5rem;
# #         color: white;
# #     }
    
# #     .voice-button:hover {
# #         transform: scale(1.15);
# #         box-shadow: 0 12px 35px rgba(255, 107, 107, 0.6);
# #     }
    
# #     .voice-button.recording {
# #         animation: pulse 1.5s infinite;
# #         background: linear-gradient(135deg, #ff4757, #ff3838);
# #     }
    
# #     .voice-button.speaking {
# #         background: linear-gradient(135deg, #5f27cd, #341f97);
# #         animation: speak-pulse 2s infinite;
# #     }
    
# #     @keyframes pulse {
# #         0% { transform: scale(1); }
# #         50% { transform: scale(1.15); }
# #         100% { transform: scale(1); }
# #     }
    
# #     @keyframes speak-pulse {
# #         0%, 100% { opacity: 1; }
# #         50% { opacity: 0.7; }
# #     }
    
# #     .language-selector {
# #         background: rgba(255, 255, 255, 0.9);
# #         border: 1px solid rgba(255, 255, 255, 0.3);
# #         border-radius: 12px;
# #         padding: 0.5rem;
# #         margin-bottom: 1rem;
# #     }
    
# #     .offer-card {
# #         background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
# #         color: white;
# #         border-radius: 20px;
# #         padding: 2rem;
# #         margin: 1.5rem 0;
# #         box-shadow: 0 15px 50px rgba(102, 126, 234, 0.4);
# #         position: relative;
# #         overflow: hidden;
# #     }
    
# #     .offer-card::before {
# #         content: '';
# #         position: absolute;
# #         top: 0;
# #         left: -100%;
# #         width: 100%;
# #         height: 100%;
# #         background: linear-gradient(90deg, transparent, rgba(255,255,255,0.1), transparent);
# #         animation: shimmer 3s infinite;
# #     }
    
# #     @keyframes shimmer {
# #         0% { left: -100%; }
# #         100% { left: 100%; }
# #     }
    
# #     .emi-highlight {
# #         font-size: 1.8rem;
# #         font-weight: 800;
# #         background: rgba(255, 255, 255, 0.2);
# #         padding: 1rem 1.5rem;
# #         border-radius: 16px;
# #         display: inline-block;
# #         margin-top: 1rem;
# #         backdrop-filter: blur(10px);
# #     }
    
# #     .status-badge {
# #         display: inline-flex;
# #         align-items: center;
# #         gap: 0.5rem;
# #         padding: 0.5rem 1rem;
# #         border-radius: 25px;
# #         font-size: 0.85rem;
# #         font-weight: 600;
# #         backdrop-filter: blur(10px);
# #     }
    
# #     .status-success {
# #         background: rgba(34, 197, 94, 0.2);
# #         color: #16a34a;
# #         border: 1px solid rgba(34, 197, 94, 0.3);
# #     }
    
# #     .status-warning {
# #         background: rgba(245, 158, 11, 0.2);
# #         color: #d97706;
# #         border: 1px solid rgba(245, 158, 11, 0.3);
# #     }
    
# #     .chat-container {
# #         max-height: 400px;
# #         overflow-y: auto;
# #         padding: 1rem;
# #         background: rgba(255, 255, 255, 0.05);
# #         border-radius: 16px;
# #         margin: 1rem 0;
# #     }
    
# #     .chat-bubble {
# #         background: rgba(102, 126, 234, 0.15);
# #         border-radius: 20px 20px 20px 8px;
# #         padding: 1.2rem;
# #         margin: 0.8rem 0;
# #         border-left: 4px solid #667eea;
# #         backdrop-filter: blur(10px);
# #         animation: fadeIn 0.5s ease-out;
# #     }
    
# #     .user-bubble {
# #         background: rgba(118, 75, 162, 0.15);
# #         border-radius: 20px 20px 8px 20px;
# #         padding: 1.2rem;
# #         margin: 0.8rem 0;
# #         border-right: 4px solid #764ba2;
# #         text-align: right;
# #         backdrop-filter: blur(10px);
# #         animation: fadeIn 0.5s ease-out;
# #     }
    
# #     @keyframes fadeIn {
# #         from { opacity: 0; transform: translateY(10px); }
# #         to { opacity: 1; transform: translateY(0); }
# #     }
    
# #     .metric-card {
# #         background: rgba(255, 255, 255, 0.1);
# #         border-radius: 16px;
# #         padding: 1.5rem;
# #         text-align: center;
# #         backdrop-filter: blur(10px);
# #         border: 1px solid rgba(255, 255, 255, 0.2);
# #         transition: all 0.3s ease;
# #     }
    
# #     .metric-card:hover {
# #         transform: translateY(-2px);
# #         background: rgba(255, 255, 255, 0.15);
# #     }
    
# #     .audio-visualizer {
# #         display: flex;
# #         justify-content: center;
# #         align-items: end;
# #         height: 40px;
# #         gap: 3px;
# #         margin: 1rem 0;
# #     }
    
# #     .audio-bar {
# #         width: 4px;
# #         background: linear-gradient(to top, #667eea, #764ba2);
# #         border-radius: 2px;
# #         animation: audioWave 1s infinite ease-in-out;
# #     }
    
# #     .audio-bar:nth-child(2) { animation-delay: 0.1s; }
# #     .audio-bar:nth-child(3) { animation-delay: 0.2s; }
# #     .audio-bar:nth-child(4) { animation-delay: 0.3s; }
# #     .audio-bar:nth-child(5) { animation-delay: 0.4s; }
    
# #     @keyframes audioWave {
# #         0%, 40%, 100% { height: 8px; }
# #         20% { height: 30px; }
# #     }
    
# #     .stButton > button {
# #         background: linear-gradient(135deg, #667eea, #764ba2);
# #         color: white;
# #         border: none;
# #         border-radius: 12px;
# #         padding: 0.75rem 2rem;
# #         font-weight: 600;
# #         transition: all 0.3s ease;
# #         box-shadow: 0 6px 20px rgba(102, 126, 234, 0.3);
# #     }
    
# #     .stButton > button:hover {
# #         transform: translateY(-2px);
# #         box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
# #     }
    
# #     .stSelectbox > div > div {
# #         background: rgba(255, 255, 255, 0.9);
# #         border-radius: 12px;
# #         border: 1px solid rgba(255, 255, 255, 0.3);
# #     }
    
# #     .stTextArea > div > div > textarea {
# #         background: rgba(255, 255, 255, 0.9);
# #         border-radius: 12px;
# #         border: 1px solid rgba(255, 255, 255, 0.3);
# #     }
    
# #     .feature-grid {
# #         display: grid;
# #         grid-template-columns: repeat(2, 1fr);
# #         gap: 1rem;
# #         margin: 2rem 0;
# #     }
    
# #     .feature-item {
# #         background: rgba(255, 255, 255, 0.1);
# #         border-radius: 12px;
# #         padding: 1rem;
# #         text-align: center;
# #         backdrop-filter: blur(10px);
# #         border: 1px solid rgba(255, 255, 255, 0.2);
# #     }
# # </style>
# # """, unsafe_allow_html=True)

# # # Initialize session state
# # def initialize_session():
# #     defaults = {
# #         'language': 'English',
# #         'consent_given': False,
# #         'kyc_completed': False,
# #         'id_document': None,
# #         'selfie_image': None,
# #         'sms_data': "",
# #         'credit_analysis': None,
# #         'loan_offer': None,
# #         'chat_history': [],
# #         'voice_recording': False,
# #         'ai_speaking': False,
# #         'offline_queue': [],
# #         'network_status': True,
# #         'ai_mode': 'mock' if USE_MOCK_AI else 'gemini'
# #     }
    
# #     for key, value in defaults.items():
# #         if key not in st.session_state:
# #             st.session_state[key] = value

# # initialize_session()

# # # Enhanced language support
# # SUPPORTED_LANGUAGES = {
# #     'English': {
# #         'code': 'en',
# #         'voice_code': 'en-US',
# #         'tts_code': 'en',
# #         'flag': '🇺🇸',
# #         'app_title': 'LoanFlow AI',
# #         'app_subtitle': 'Next Generation Smart Lending Platform',
# #         'start_application': 'Start Your Loan Journey',
# #         'upload_id': 'Upload ID Document',
# #         'take_selfie': 'Take Selfie',
# #         'analyze_income': 'Analyze Income',
# #         'speak_question': 'Ask me anything...',
# #         'listening': 'Listening...',
# #         'processing': 'Processing...',
# #         'voice_chat': 'Voice Chat',
# #         'text_chat': 'Text Chat'
# #     },
# #     'Hindi': {
# #         'code': 'hi',
# #         'voice_code': 'hi-IN',
# #         'tts_code': 'hi',
# #         'flag': '🇮🇳',
# #         'app_title': 'लोनफ्लो एआई',
# #         'app_subtitle': 'अगली पीढ़ी का स्मार्ट लेंडिंग प्लेटफॉर्म',
# #         'start_application': 'अपना लोन जर्नी शुरू करें',
# #         'upload_id': 'आईडी दस्तावेज अपलोड करें',
# #         'take_selfie': 'सेल्फी लें',
# #         'analyze_income': 'आय का विश्लेषण करें',
# #         'speak_question': 'मुझसे कुछ भी पूछें...',
# #         'listening': 'सुन रहा हूँ...',
# #         'processing': 'प्रोसेसिंग...',
# #         'voice_chat': 'आवाज़ चैट',
# #         'text_chat': 'टेक्स्ट चैट'
# #     },
# #     'Spanish': {
# #         'code': 'es',
# #         'voice_code': 'es-ES',
# #         'tts_code': 'es',
# #         'flag': '🇪🇸',
# #         'app_title': 'LoanFlow AI',
# #         'app_subtitle': 'Plataforma de Préstamos Inteligente de Próxima Generación',
# #         'start_application': 'Comienza tu Viaje de Préstamo',
# #         'upload_id': 'Subir Documento de Identidad',
# #         'take_selfie': 'Tomar Selfie',
# #         'analyze_income': 'Analizar Ingresos',
# #         'speak_question': 'Pregúntame cualquier cosa...',
# #         'listening': 'Escuchando...',
# #         'processing': 'Procesando...',
# #         'voice_chat': 'Chat de Voz',
# #         'text_chat': 'Chat de Texto'
# #     },
# #     'French': {
# #         'code': 'fr',
# #         'voice_code': 'fr-FR',
# #         'tts_code': 'fr',
# #         'flag': '🇫🇷',
# #         'app_title': 'LoanFlow AI',
# #         'app_subtitle': 'Plateforme de Prêt Intelligent de Nouvelle Génération',
# #         'start_application': 'Commencer Votre Parcours de Prêt',
# #         'upload_id': 'Télécharger Document d\'Identité',
# #         'take_selfie': 'Prendre un Selfie',
# #         'analyze_income': 'Analyser les Revenus',
# #         'speak_question': 'Demandez-moi n\'importe quoi...',
# #         'listening': 'Écoute...',
# #         'processing': 'Traitement...',
# #         'voice_chat': 'Chat Vocal',
# #         'text_chat': 'Chat Texte'
# #     },
# #     'German': {
# #         'code': 'de',
# #         'voice_code': 'de-DE',
# #         'tts_code': 'de',
# #         'flag': '🇩🇪',
# #         'app_title': 'LoanFlow AI',
# #         'app_subtitle': 'Intelligente Kreditplattform der Nächsten Generation',
# #         'start_application': 'Beginnen Sie Ihre Kreditreise',
# #         'upload_id': 'Ausweis Hochladen',
# #         'take_selfie': 'Selfie Machen',
# #         'analyze_income': 'Einkommen Analysieren',
# #         'speak_question': 'Frag mich alles...',
# #         'listening': 'Höre zu...',
# #         'processing': 'Wird bearbeitet...',
# #         'voice_chat': 'Sprach-Chat',
# #         'text_chat': 'Text-Chat'
# #     }
# # }

# # def get_text(key, lang='English'):
# #     return SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES['English']).get(key, key)

# # # Text-to-Speech Engine
# # class TTSEngine:
# #     def __init__(self):
# #         if SPEECH_ENABLED:
# #             try:
# #                 self.engine = pyttsx3.init()
# #                 self.available = True
# #             except:
# #                 self.available = False
# #         else:
# #             self.available = False
    
# #     def speak(self, text, language='en'):
# #         if not self.available:
# #             return False
        
# #         try:
# #             # Set language-specific voice properties
# #             voices = self.engine.getProperty('voices')
# #             for voice in voices:
# #                 if language in voice.id.lower():
# #                     self.engine.setProperty('voice', voice.id)
# #                     break
            
# #             # Adjust speech rate and volume
# #             self.engine.setProperty('rate', 150)
# #             self.engine.setProperty('volume', 0.9)
            
# #             # Speak in a separate thread to avoid blocking
# #             def speak_thread():
# #                 self.engine.say(text)
# #                 self.engine.runAndWait()
            
# #             thread = threading.Thread(target=speak_thread)
# #             thread.start()
# #             return True
# #         except Exception as e:
# #             st.error(f"TTS Error: {str(e)}")
# #             return False

# # # Enhanced Speech Processing
# # class EnhancedSpeechProcessor:
# #     def __init__(self):
# #         if SPEECH_ENABLED:
# #             self.recognizer = sr.Recognizer()
# #             self.microphone = sr.Microphone()
# #             self.tts = TTSEngine()
# #             # Optimize recognizer settings
# #             self.recognizer.energy_threshold = 4000
# #             self.recognizer.dynamic_energy_threshold = True
# #             self.recognizer.pause_threshold = 1.0
# #             self.recognizer.phrase_threshold = 0.3
# #         else:
# #             self.tts = None
    
# #     def process_audio(self, audio_data, language="en-US"):
# #         if not SPEECH_ENABLED:
# #             return "Speech recognition not available"
        
# #         try:
# #             text = self.recognizer.recognize_google(audio_data, language=language)
# #             return text
# #         except sr.UnknownValueError:
# #             return "Could not understand audio. Please speak clearly."
# #         except sr.RequestError as e:
# #             return f"Speech recognition service error: {e}"
    
# #     def listen_for_speech(self, timeout=8, phrase_time_limit=15):
# #         if not SPEECH_ENABLED:
# #             return None
        
# #         try:
# #             with self.microphone as source:
# #                 self.recognizer.adjust_for_ambient_noise(source, duration=1)
# #                 audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
# #                 return audio
# #         except sr.WaitTimeoutError:
# #             return None
# #         except Exception as e:
# #             st.error(f"Audio capture error: {str(e)}")
# #             return None
    
# #     def speak_response(self, text, language='en'):
# #         if self.tts and self.tts.available:
# #             return self.tts.speak(text, language)
# #         return False

# # speech_processor = EnhancedSpeechProcessor()

# # # Advanced AI Integration with Gemini Flash 2.0
# # def query_gemini_ai(prompt, mode="general", language="English"):
# #     if USE_MOCK_AI or not GEMINI_API_KEY or not GENAI_AVAILABLE:
# #         # Enhanced mock responses
# #         if mode == "credit_analysis":
# #             return {
# #                 'average_income': random.randint(25000, 80000),
# #                 'total_expenses': random.randint(15000, 45000),
# #                 'income_frequency': random.randint(8, 15),
# #                 'expense_frequency': random.randint(20, 40),
# #                 'debt_to_income_ratio': random.uniform(0.3, 0.8),
# #                 'income_stability_score': random.uniform(0.6, 0.95),
# #                 'credit_narrative': f"Mock analysis: Detected stable income pattern with good financial discipline."
# #             }
# #         else:
# #             responses = {
# #                 'English': [
# #                     f"I understand you're asking about: {prompt[:80]}... Let me help you with that!",
# #                     "This is a demonstration of our AI assistant. I'm here to help with your loan queries!",
# #                     "Great question! In our full system, I would provide detailed assistance with loan applications.",
# #                 ],
# #                 'Hindi': [
# #                     f"मैं समझ गया हूँ कि आप पूछ रहे हैं: {prompt[:80]}... मैं आपकी मदद करूंगा!",
# #                     "यह हमारे AI सहायक का एक प्रदर्शन है। मैं आपके लोन संबंधी प्रश्नों में मदद करूंगा!",
# #                     "बहुत बढ़िया प्रश्न! हमारे पूर्ण सिस्टम में, मैं लोन आवेदन के साथ विस्तृत सहायता प्रदान करूंगा।"
# #                 ]
# #             }
# #             return {"response": random.choice(responses.get(language, responses['English']))}
    
# #     try:
# #         # Use Gemini Flash 2.0
# #         model = genai.GenerativeModel("gemini-2.0-flash-exp")
        
# #         lang_code = SUPPORTED_LANGUAGES[language]['code']
        
# #         if mode == "credit_analysis":
# #             system_prompt = f"""
# #             You are a financial analyst AI. Analyze the following SMS banking data for credit assessment.
# #             Respond in {language} language.
            
# #             Extract and return structured information in JSON format:
# #             {{
# #                 "average_income": <monthly average income in INR>,
# #                 "total_expenses": <sum of all expenses in INR>,
# #                 "income_frequency": <count of income transactions>,
# #                 "expense_frequency": <count of expense transactions>,
# #                 "debt_to_income_ratio": <expense to income ratio as decimal>,
# #                 "income_stability_score": <0-1 score for income stability>,
# #                 "credit_narrative": <brief analysis summary in {language}>,
# #                 "risk_factors": [<list of identified risks>],
# #                 "positive_indicators": [<list of positive financial behaviors>]
# #             }}
            
# #             SMS Data:
# #             {prompt}
# #             """
            
# #             response = model.generate_content(system_prompt)
# #             text = response.text.strip()
            
# #             # Extract JSON from response
# #             json_start = text.find('{')
# #             json_end = text.rfind('}') + 1
            
# #             if json_start != -1 and json_end > json_start:
# #                 try:
# #                     return json.loads(text[json_start:json_end])
# #                 except json.JSONDecodeError:
# #                     # Fallback to mock data if JSON parsing fails
# #                     return {
# #                         'average_income': 45000,
# #                         'total_expenses': 28000,
# #                         'income_frequency': 12,
# #                         'expense_frequency': 35,
# #                         'debt_to_income_ratio': 0.62,
# #                         'income_stability_score': 0.85,
# #                         'credit_narrative': text[:200] + "...",
# #                         'error': 'JSON parsing failed, showing partial analysis'
# #                     }
            
# #             return {"raw_response": text, "error": "Could not extract structured data"}
        
# #         else:
# #             # General AI assistant
# #             context_prompt = f"""
# #             You are a helpful financial assistant for a loan application platform.
# #             User language: {language}
            
# #             Provide helpful, accurate, and concise responses about:
# #             - Loan eligibility and requirements
# #             - Documentation needed
# #             - Interest rates and EMI calculations
# #             - Credit scores and financial advice
# #             - Application process guidance
            
# #             Respond in {language} language.
            
# #             User query: {prompt}
# #             """
            
# #             response = model.generate_content(context_prompt)
# #             return {"response": response.text}
            
# #     except Exception as e:
# #         return {"error": f"AI service error: {str(e)}", "fallback": "Service temporarily unavailable. Please try again."}

# # # Enhanced blur detection
# # def detect_image_blur(image_bytes, threshold=100.0):
# #     try:
# #         nparr = np.frombuffer(image_bytes, np.uint8)
# #         image = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
# #         if image is None:
# #             return True
        
# #         # Use Laplacian variance for blur detection
# #         variance = cv2.Laplacian(image, cv2.CV_64F).var()
# #         return variance < threshold
# #     except Exception:
# #         return True

# # # Advanced EMI calculation with fees
# # def calculate_comprehensive_emi(principal, annual_rate, tenure_months, processing_fee_percent=2.0):
# #     if tenure_months <= 0:
# #         return {}
    
# #     # Calculate processing fee
# #     processing_fee = max(principal * (processing_fee_percent / 100), 500)
    
# #     # EMI calculation
# #     monthly_rate = annual_rate / (12 * 100)
# #     if monthly_rate == 0:
# #         emi = principal / tenure_months
# #     else:
# #         emi = principal * monthly_rate * (1 + monthly_rate) ** tenure_months / ((1 + monthly_rate) ** tenure_months - 1)
    
# #     total_interest = (emi * tenure_months) - principal
# #     total_payable = (emi * tenure_months) + processing_fee
    
# #     return {
# #         'emi_amount': round(emi, 2),
# #         'processing_fee': round(processing_fee, 2),
# #         'total_interest': round(total_interest, 2),
# #         'total_payable': round(total_payable, 2),
# #         'monthly_rate': round(monthly_rate * 100, 4)
# #     }

# # # Header
# # current_lang = st.session_state.language
# # st.markdown(f"""
# # <div class="main-header">
# #     <div class="app-title">🚀 {get_text('app_title', current_lang)}</div>
# #     <div class="app-subtitle">{get_text('app_subtitle', current_lang)}</div>
# # </div>
# # """, unsafe_allow_html=True)

# # # Language selector in sidebar
# # st.sidebar.markdown("### 🌍 Language Selection")
# # selected_language = st.sidebar.selectbox(
# #     "Choose your language:",
# #     list(SUPPORTED_LANGUAGES.keys()),
# #     index=list(SUPPORTED_LANGUAGES.keys()).index(st.session_state.language),
# #     format_func=lambda x: f"{SUPPORTED_LANGUAGES[x]['flag']} {x}"
# # )

# # if selected_language != st.session_state.language:
# #     st.session_state.language = selected_language
# #     st.rerun()

# # # Navigation menu
# # selected_tab = option_menu(
# #     menu_title=None,
# #     options=["Home", "Apply", "Assistant", "Repay", "Settings"],
# #     icons=["house-heart", "file-earmark-plus", "robot", "credit-card-2-front", "gear"],
# #     menu_icon="cast",
# #     default_index=0,
# #     orientation="horizontal",
# #     styles={
# #         "container": {"padding": "0!important", "background-color": "rgba(255,255,255,0.1)", "border-radius": "15px", "margin": "1rem 0"},
# #         "nav-link": {
# #             "font-size": "14px",
# #             "text-align": "center",
# #             "margin": "0px",
# #             "padding": "12px 16px",
# #             "border-radius": "12px",
# #             "color": "white",
# #             "font-weight": "500"
# #         },
# #         "nav-link-selected": {"background-color": "rgba(255,255,255,0.2)", "backdrop-filter": "blur(10px)"},
# #     },
# # )

# # # HOME TAB
# # if selected_tab == "Home":
# #     st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    
# #     st.markdown(f"### 👋 Welcome to Smart Lending")
    
# #     # Feature grid
# #     st.markdown("""
# #     <div class="feature-grid">
# #         <div class="feature-item">
# #             <div style="font-size: 2rem; margin-bottom: 0.5rem;">🎙️</div>
# #             <strong>Voice AI</strong><br>
# #             <small>Talk naturally in your language</small>
# #         </div>
# #         <div class="feature-item">
# #             <div style="font-size: 2rem; margin-bottom: 0.5rem;">⚡</div>
# #             <strong>Instant Processing</strong><br>
# #             <small>Get approved in minutes</small>
# #         </div>
# #         <div class="feature-item">
# #             <div style="font-size: 2rem; margin-bottom: 0.5rem;">🔒</div>
# #             <strong>Secure & Private</strong><br>
# #             <small>Bank-grade security</small>
# #         </div>
# #         <div class="feature-item">
# #             <div style="font-size: 2rem; margin-bottom: 0.5rem;">🌐</div>
# #             <strong>Multi-language</strong><br>
# #             <small>5 languages supported</small>
# #         </div>
# #     </div>
# #     """, unsafe_allow_html=True)
    
# #     col1, col2 = st.columns([2, 1])
    
# #     with col1:
# #         if st.button(f"🚀 {get_text('start_application', current_lang)}", key="start_btn"):
# #             st.session_state.consent_given = True
# #             st.success("Ready to proceed!")
            
# #         if st.session_state.consent_given:
# #             st.markdown('<div class="status-badge status-success">✅ Ready to Apply</div>', unsafe_allow_html=True)
    
# #     with col2:
# #         # Network status indicator
# #         status_color = "#22c55e" if st.session_state.network_status else "#ef4444"
# #         status_text = "Online" if st.session_state.network_status else "Offline"
# #         st.markdown(f"""
# #         <div class="metric-card">
# #             <div style="font-size: 1.5rem; color: {status_color};">
# #                 {"🌐" if st.session_state.network_status else "📶"}
# #             </div>
# #             <small>{status_text}</small>
# #         </div>
# #         """, unsafe_allow_html=True)
    
# #     st.markdown('</div>', unsafe_allow_html=True)

# # # APPLY TAB
# # elif selected_tab == "Apply":
# #     st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    
# #     # Consent section
# #     if not st.session_state.consent_given:
# #         st.markdown("### ✋ Consent Required")
# #         st.info("We need your consent to process your loan application and analyze your financial data.")
        
# #         if st.button("✅ Give Consent", key="consent_btn"):
# #             st.session_state.consent_given = True
# #             st.success("Consent recorded!")
# #             st.rerun()
    
# #     else:
# #         st.markdown('<div class="status-badge status-success">✅ Consent Given</div>', unsafe_allow_html=True)
    
# #     st.markdown("---")
    
# #     # Step 1: eKYC
# #     st.markdown("### 📋 Step 1: Identity Verification")
    
# #     col1, col2 = st.columns(2)
    
# #     with col1:
# #         id_upload = st.file_uploader(
# #             f"📄 {get_text('upload_id', current_lang)}", 
# #             type=["png", "jpg", "jpeg"],
# #             help="Upload Aadhaar, PAN, Passport, or Driving License"
# #         )
# #         if id_upload:
# #             st.session_state.id_document = id_upload.getvalue()
# #             st.image(id_upload, width=200, caption="ID Document")
    
# #     with col2:
# #         selfie_upload = st.file_uploader(
# #             f"🤳 {get_text('take_selfie', current_lang)}", 
# #             type=["png", "jpg", "jpeg"],
# #             help="Take a clear selfie for identity verification"
# #         )
# #         if selfie_upload:
# #             st.session_state.selfie_image = selfie_upload.getvalue()
# #             st.image(selfie_upload, width=150, caption="Selfie")
    
# #     if st.button("🔍 Verify Identity"):
# #         if not st.session_state.selfie_image:
# #             st.error("Please upload a selfie first")
# #         elif detect_image_blur(st.session_state.selfie_image):
# #             st.warning("⚠️ Image appears blurry. Please retake in better lighting.")
# #         else:
# #             with st.spinner("Verifying identity..."):
# #                 time.sleep(2)
# #                 st.session_state.kyc_completed = True
# #                 st.success("✅ Identity verified successfully!")
    
# #     st.markdown("---")
    
# #     # Step 2: Income Analysis
# #     st.markdown(f"### 💰 Step 2: {get_text('analyze_income', current_lang)}")
    
# #     st.info("📱 Paste your bank SMS messages below for automated income analysis")
    
# #     sms_input = st.text_area(
# #         "SMS Messages",
# #         value=st.session_state.sms_data,
# #         height=150,
# #         placeholder="Paste SMS messages here, one per line...\nExample:\nAcnt XX1234 credited with INR 25000.00 on 15-Dec salary\nAcnt XX1234 debited with INR 5000.00 on 16-Dec EMI payment"
# #     )
    
# #     if st.button("🤖 Analyze Income Pattern"):
# #         if not sms_input.strip():
# #             st.error("Please provide SMS data for analysis")
# #         else:
# #             st.session_state.sms_data = sms_input
            
# #             with st.spinner("Analyzing your income pattern..."):
# #                 analysis = query_gemini_ai(sms_input, mode="credit_analysis", language=current_lang)
# #                 st.session_state.credit_analysis = analysis
                
# #                 if "error" not in analysis:
# #                     st.success("✅ Income analysis completed!")
                    
# #                     # Display results
# #                     st.markdown("#### 📊 Your Credit Profile")
                    
# #                     col1, col2, col3 = st.columns(3)
# #                     with col1:
# #                         st.metric("Avg Monthly Income", f"₹{analysis.get('average_income', 0):,.0f}")
# #                     with col2:
# #                         st.metric("Total Expenses", f"₹{analysis.get('total_expenses', 0):,.0f}")
# #                     with col3:
# #                         stability_score = analysis.get('income_stability_score', 0)
# #                         st.metric("Stability Score", f"{stability_score:.1%}")
                    
# #                     st.info(analysis.get('credit_narrative', 'Analysis completed'))
                    
# #                     # Additional insights
# #                     if 'risk_factors' in analysis and analysis['risk_factors']:
# #                         st.markdown("**⚠️ Risk Factors:**")
# #                         for risk in analysis['risk_factors']:
# #                             st.markdown(f"• {risk}")
                    
# #                     if 'positive_indicators' in analysis and analysis['positive_indicators']:
# #                         st.markdown("**✅ Positive Indicators:**")
# #                         for positive in analysis['positive_indicators']:
# #                             st.markdown(f"• {positive}")
# #                 else:
# #                     st.error("Analysis failed. Please try again or check your SMS format.")
    
# #     st.markdown("---")
    
# #     # Step 3: Loan Configuration
# #     st.markdown("### 💳 Step 3: Loan Configuration")
    
# #     col1, col2, col3 = st.columns(3)
    
# #     with col1:
# #         loan_amount = st.number_input("Loan Amount (₹)", min_value=5000, max_value=500000, 
# #                                     value=25000, step=1000)
    
# #     with col2:
# #         tenure = st.selectbox("Tenure (Months)", [6, 12, 18, 24, 36, 48], index=1)
    
# #     with col3:
# #         interest_rate = st.slider("Interest Rate (%)", 8.0, 24.0, 15.0, step=0.5)
    
# #     if st.button("💡 Generate Loan Offer"):
# #         emi_details = calculate_comprehensive_emi(loan_amount, interest_rate, tenure)
        
# #         offer_details = {
# #             'principal': loan_amount,
# #             'tenure_months': tenure,
# #             'interest_rate': interest_rate,
# #             **emi_details
# #         }
        
# #         st.session_state.loan_offer = offer_details
        
# #         # Display offer card
# #         st.markdown(f"""
# #         <div class="offer-card">
# #             <h4 style="margin-top: 0;">🎉 Your Personalized Loan Offer</h4>
# #             <div style="display: flex; justify-content: space-between; align-items: center; margin: 1rem 0;">
# #                 <div>
# #                     <strong style="font-size: 1.3rem;">₹{loan_amount:,}</strong>
# #                     <div style="opacity: 0.9;">for {tenure} months • {interest_rate}% APR</div>
# #                 </div>
# #                 <div class="emi-highlight">
# #                     EMI ₹{emi_details['emi_amount']:,.0f}
# #                 </div>
# #             </div>
# #             <hr style="border-color: rgba(255,255,255,0.3); margin: 1rem 0;">
# #             <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; font-size: 0.9rem;">
# #                 <div>Processing Fee: ₹{emi_details['processing_fee']:,.0f}</div>
# #                 <div>Total Interest: ₹{emi_details['total_interest']:,.0f}</div>
# #             </div>
# #             <div style="margin-top: 0.5rem; font-weight: 600;">
# #                 Total Payable: ₹{emi_details['total_payable']:,.0f}
# #             </div>
# #         </div>
# #         """, unsafe_allow_html=True)
    
# #     if st.session_state.loan_offer and st.button("✅ Accept Loan Offer"):
# #         st.success("🎉 Congratulations! Loan offer accepted. Proceed to setup repayment.")
# #         st.balloons()
    
# #     st.markdown('</div>', unsafe_allow_html=True)

# # # ASSISTANT TAB
# # elif selected_tab == "Assistant":
# #     st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    
# #     st.markdown(f"### 🤖 AI Assistant")
# #     st.markdown(f"Ask questions about loans, eligibility, or get help with your application in {current_lang}.")
    
# #     # Voice controls
# #     if SPEECH_ENABLED:
# #         st.markdown("### 🎙️ Voice Interaction")
        
# #         col1, col2, col3 = st.columns([1, 1, 1])
        
# #         with col1:
# #             if st.button("🎤 Voice Chat", key="voice_chat_btn", help="Click and speak"):
# #                 st.session_state.voice_recording = True
# #                 st.rerun()
        
# #         with col2:
# #             if st.button("🔊 Enable AI Speech", key="enable_tts"):
# #                 st.session_state.ai_speaking = not st.session_state.ai_speaking
# #                 status = "enabled" if st.session_state.ai_speaking else "disabled"
# #                 st.info(f"AI speech {status}")
        
# #         with col3:
# #             if st.button("🔇 Stop All", key="stop_all"):
# #                 st.session_state.voice_recording = False
# #                 st.session_state.ai_speaking = False
# #                 st.info("All audio stopped")
        
# #         # Voice recording interface
# #         if st.session_state.voice_recording:
# #             st.markdown('<div class="audio-visualizer">' + 
# #                        ''.join([f'<div class="audio-bar" style="height: {random.randint(8, 35)}px;"></div>' for _ in range(5)]) +
# #                        '</div>', unsafe_allow_html=True)
            
# #             st.markdown(f"<div style='text-align: center; color: #667eea;'><strong>🎧 {get_text('listening', current_lang)}</strong></div>", unsafe_allow_html=True)
            
# #             try:
# #                 lang_config = SUPPORTED_LANGUAGES[current_lang]
# #                 audio_data = speech_processor.listen_for_speech(timeout=10, phrase_time_limit=20)
# #                 st.session_state.voice_recording = False
                
# #                 if audio_data:
# #                     with st.spinner(f"🔄 {get_text('processing', current_lang)}"):
# #                         transcribed_text = speech_processor.process_audio(audio_data, lang_config['voice_code'])
                        
# #                         if transcribed_text and "error" not in transcribed_text.lower():
# #                             st.success(f"🎯 Heard: {transcribed_text}")
                            
# #                             # Process with AI
# #                             ai_response = query_gemini_ai(transcribed_text, mode="general", language=current_lang)
# #                             response_text = ai_response.get('response', 'Sorry, I could not process that.')
                            
# #                             # Add to chat history
# #                             st.session_state.chat_history.append({
# #                                 'user': transcribed_text,
# #                                 'assistant': response_text,
# #                                 'timestamp': datetime.now().strftime("%H:%M"),
# #                                 'language': current_lang
# #                             })
                            
# #                             # Speak response if enabled
# #                             if st.session_state.ai_speaking:
# #                                 speech_processor.speak_response(response_text, lang_config['tts_code'])
                                
# #                         else:
# #                             st.error("Could not understand. Please try again or use text input.")
# #                 else:
# #                     st.warning("No speech detected. Please try again.")
# #             except Exception as e:
# #                 st.error(f"Voice input failed: {str(e)}")
# #             finally:
# #                 st.session_state.voice_recording = False
# #                 st.rerun()
    
# #     else:
# #         st.info("🔧 Voice features not available. Install speech recognition packages for full functionality.")
    
# #     st.markdown("---")
    
# #     # Text input section
# #     st.markdown(f"### 💬 {get_text('text_chat', current_lang)}")
# #     user_question = st.text_area(
# #         "Type your question:",
# #         height=100,
# #         placeholder=get_text('speak_question', current_lang)
# #     )
    
# #     col1, col2 = st.columns([3, 1])
# #     with col1:
# #         if st.button("📤 Send Question"):
# #             if user_question.strip():
# #                 with st.spinner(get_text('processing', current_lang)):
# #                     ai_response = query_gemini_ai(user_question, mode="general", language=current_lang)
# #                     response_text = ai_response.get('response', 'I apologize, I could not process your question.')
                    
# #                     # Add to chat history
# #                     st.session_state.chat_history.append({
# #                         'user': user_question,
# #                         'assistant': response_text,
# #                         'timestamp': datetime.now().strftime("%H:%M"),
# #                         'language': current_lang
# #                     })
                    
# #                     # Speak response if enabled
# #                     if st.session_state.ai_speaking and SPEECH_ENABLED:
# #                         lang_config = SUPPORTED_LANGUAGES[current_lang]
# #                         speech_processor.speak_response(response_text, lang_config['tts_code'])
                    
# #                     st.rerun()
# #             else:
# #                 st.warning("Please enter a question.")
    
# #     with col2:
# #         if st.button("🗑️ Clear Chat"):
# #             st.session_state.chat_history = []
# #             st.rerun()
    
# #     # Chat history
# #     if st.session_state.chat_history:
# #         st.markdown("---")
# #         st.markdown("### 💬 Conversation History")
        
# #         chat_container = st.container()
# #         with chat_container:
# #             for chat in reversed(st.session_state.chat_history[-8:]):
# #                 st.markdown(f"""
# #                 <div class="user-bubble">
# #                     <strong>You ({chat['timestamp']}):</strong><br>
# #                     {chat['user']}
# #                 </div>
# #                 """, unsafe_allow_html=True)
                
# #                 st.markdown(f"""
# #                 <div class="chat-bubble">
# #                     <strong>🤖 Assistant:</strong><br>
# #                     {chat['assistant']}
# #                 </div>
# #                 """, unsafe_allow_html=True)
    
# #     st.markdown('</div>', unsafe_allow_html=True)

# # # REPAY TAB
# # elif selected_tab == "Repay":
# #     st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    
# #     st.markdown("### 💳 Repayment Management")
    
# #     if not st.session_state.loan_offer:
# #         st.info("🔔 Please complete your loan application first.")
# #     else:
# #         offer = st.session_state.loan_offer
        
# #         # Loan summary
# #         st.markdown("#### 📋 Active Loan Summary")
        
# #         col1, col2, col3 = st.columns(3)
# #         with col1:
# #             st.markdown(f"""
# #             <div class="metric-card">
# #                 <div style="font-size: 1.1rem; font-weight: 600;">Loan Amount</div>
# #                 <div style="font-size: 1.3rem; color: #667eea;">₹{offer['principal']:,}</div>
# #             </div>
# #             """, unsafe_allow_html=True)
        
# #         with col2:
# #             st.markdown(f"""
# #             <div class="metric-card">
# #                 <div style="font-size: 1.1rem; font-weight: 600;">Monthly EMI</div>
# #                 <div style="font-size: 1.3rem; color: #764ba2;">₹{offer['emi_amount']:,.0f}</div>
# #             </div>
# #             """, unsafe_allow_html=True)
        
# #         with col3:
# #             st.markdown(f"""
# #             <div class="metric-card">
# #                 <div style="font-size: 1.1rem; font-weight: 600;">Remaining</div>
# #                 <div style="font-size: 1.3rem; color: #22c55e;">{offer['tenure_months']} months</div>
# #             </div>
# #             """, unsafe_allow_html=True)
        
# #         st.markdown("---")
        
# #         # Payment method setup
# #         st.markdown("#### 🏦 Setup Autopay")
        
# #         payment_method = st.selectbox(
# #             "Choose repayment method:",
# #             ["UPI AutoPay", "Bank Auto-Debit (NACH)", "Credit Card", "Digital Wallet", "Manual Payment"]
# #         )
        
# #         if payment_method == "UPI AutoPay":
# #             col1, col2 = st.columns(2)
# #             with col1:
# #                 upi_id = st.text_input("UPI ID", placeholder="yourname@paytm")
# #             with col2:
# #                 upi_provider = st.selectbox("UPI App", ["Google Pay", "PhonePe", "Paytm", "BHIM", "Amazon Pay"])
            
# #             if st.button("🔗 Setup UPI AutoPay"):
# #                 if upi_id:
# #                     st.success(f"✅ UPI AutoPay setup successful for {upi_id}")
# #                     st.info(f"Next debit: ₹{offer['emi_amount']:,.0f} on 5th of next month")
# #                 else:
# #                     st.error("Please enter a valid UPI ID")
        
# #         elif payment_method == "Bank Auto-Debit (NACH)":
# #             col1, col2 = st.columns(2)
# #             with col1:
# #                 account_number = st.text_input("Account Number", type="password")
# #             with col2:
# #                 ifsc_code = st.text_input("IFSC Code", placeholder="SBIN0001234")
            
# #             bank_name = st.text_input("Bank Name", placeholder="State Bank of India")
            
# #             if st.button("🏛️ Setup NACH Mandate"):
# #                 if account_number and ifsc_code and bank_name:
# #                     st.success("✅ NACH mandate initiated. You'll receive confirmation SMS.")
# #                     st.info("Mandate will be active from next EMI cycle.")
# #                 else:
# #                     st.error("Please fill all bank details")
        
# #         elif payment_method == "Credit Card":
# #             col1, col2 = st.columns(2)
# #             with col1:
# #                 card_number = st.text_input("Card Number", type="password", placeholder="**** **** **** 1234")
# #             with col2:
# #                 card_type = st.selectbox("Card Type", ["Visa", "Mastercard", "RuPay", "American Express"])
            
# #             col1, col2 = st.columns(2)
# #             with col1:
# #                 expiry_month = st.selectbox("Expiry Month", list(range(1, 13)))
# #             with col2:
# #                 expiry_year = st.selectbox("Expiry Year", list(range(2024, 2035)))
            
# #             if st.button("💳 Setup Card AutoPay"):
# #                 if card_number:
# #                     st.success("✅ Credit card autopay setup successful")
# #                 else:
# #                     st.error("Please enter valid card details")
        
# #         st.markdown("---")
        
# #         # Next payment info
# #         st.markdown("#### 📅 Upcoming Payment")
# #         next_emi_date = datetime.now() + timedelta(days=30)
        
# #         st.info(f"🗓️ **Next EMI:** ₹{offer['emi_amount']:,.0f} due on {next_emi_date.strftime('%d %B %Y')}")
        
# #         col1, col2 = st.columns(2)
# #         with col1:
# #             if st.button("💸 Pay Now"):
# #                 with st.spinner("Processing payment..."):
# #                     time.sleep(2)
# #                     txn_id = "TXN" + str(random.randint(100000, 999999))
# #                     st.success(f"✅ Payment successful!")
# #                     st.info(f"Transaction ID: {txn_id}")
# #                     st.balloons()
        
# #         with col2:
# #             if st.button("📄 Download Receipt"):
# #                 st.info("Receipt downloaded to your device")
    
# #     st.markdown('</div>', unsafe_allow_html=True)

# # # SETTINGS TAB
# # elif selected_tab == "Settings":
# #     st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    
# #     st.markdown("### ⚙️ Application Settings")
    
# #     # Language settings
# #     st.markdown("#### 🌍 Language & Accessibility")
    
# #     col1, col2 = st.columns(2)
# #     with col1:
# #         st.markdown(f"**Current Language:** {SUPPORTED_LANGUAGES[current_lang]['flag']} {current_lang}")
        
# #         voice_enabled = st.toggle("Enable Voice Features", value=SPEECH_ENABLED)
# #         tts_enabled = st.toggle("AI Speech Response", value=st.session_state.ai_speaking)
# #         st.session_state.ai_speaking = tts_enabled
    
# #     with col2:
# #         st.markdown("**Available Languages:**")
# #         for lang, config in SUPPORTED_LANGUAGES.items():
# #             status = "✅" if lang == current_lang else "⭕"
# #             st.markdown(f"{status} {config['flag']} {lang}")
    
# #     st.markdown("---")
    
# #     # Application features
# #     st.markdown("#### 🚀 Application Features")
    
# #     features_status = {
# #         "Multi-language Support": "✅ Active",
# #         "Voice Recognition": "✅ Available" if SPEECH_ENABLED else "❌ Install packages",
# #         "AI Assistant": "✅ Gemini Flash 2.0" if not USE_MOCK_AI else "🔧 Mock Mode",
# #         "Text-to-Speech": "✅ Available" if (SPEECH_ENABLED and speech_processor.tts.available) else "❌ Not available",
# #         "Identity Verification": "✅ Available",
# #         "Credit Analysis": "✅ Available",
# #         "EMI Calculator": "✅ Available",
# #         "Offline Support": "✅ Available"
# #     }
    
# #     for feature, status in features_status.items():
# #         st.markdown(f"**{feature}:** {status}")
    
# #     st.markdown("---")
    
# #     # Data management
# #     st.markdown("#### 📊 Data Management")
    
# #     data_summary = {
# #         "Identity Verification": "✅ Completed" if st.session_state.kyc_completed else "❌ Pending",
# #         "Credit Analysis": "✅ Completed" if st.session_state.credit_analysis else "❌ Pending",
# #         "Loan Application": "✅ Completed" if st.session_state.loan_offer else "❌ Pending",
# #         "Chat Messages": f"{len(st.session_state.chat_history)} messages stored"
# #     }
    
# #     for key, value in data_summary.items():
# #         st.markdown(f"**{key}:** {value}")
    
# #     col1, col2 = st.columns(2)
# #     with col1:
# #         if st.button("🔄 Reset Application Data"):
# #             keys_to_reset = ['kyc_completed', 'credit_analysis', 'loan_offer', 'sms_data']
# #             for key in keys_to_reset:
# #                 if key in st.session_state:
# #                     st.session_state[key] = None if key != 'kyc_completed' else False
# #             st.success("Application data reset successfully!")
# #             st.rerun()
    
# #     with col2:
# #         if st.button("🗑️ Clear Chat History"):
# #             st.session_state.chat_history = []
# #             st.success("Chat history cleared!")
# #             st.rerun()
    
# #     st.markdown("---")
    
# #     # App information
# #     st.markdown("#### ℹ️ About LoanFlow AI")
# #     st.markdown("""
# #     **LoanFlow AI** is a next-generation smart lending platform that combines:
    
# #     - **Artificial Intelligence** for credit assessment and customer support
# #     - **Voice Technology** for natural language interaction
# #     - **Multi-language Support** for global accessibility
# #     - **Advanced Security** for data protection
# #     - **Real-time Processing** for instant loan approvals
    
# #     Built with modern web technologies and powered by Gemini AI.
# #     """)
    
# #     st.markdown('</div>', unsafe_allow_html=True)

# # # Footer
# # st.markdown(f"""
# # <div style="text-align: center; padding: 2rem 1rem; color: rgba(255,255,255,0.8); font-size: 0.9rem; 
# #             border-top: 1px solid rgba(255,255,255,0.1); margin-top: 2rem; 
# #             background: rgba(255,255,255,0.05); border-radius: 15px; backdrop-filter: blur(10px);">
# #     <div style="margin-bottom: 0.5rem; font-weight: 600;">🚀 LoanFlow AI - Next Generation Lending Platform</div>
# #     <div style="font-size: 0.8rem; margin-bottom: 1rem;">
# #         Powered by Gemini AI • Multi-language Support • Voice-First Design
# #     </div>
# #     <div style="display: flex; justify-content: center; gap: 2rem; flex-wrap: wrap; font-size: 0.75rem; opacity: 0.8;">
# #         <span>🎙️ Voice AI</span>
# #         <span>🌍 5 Languages</span>
# #         <span>⚡ Instant Processing</span>
# #         <span>🔒 Secure</span>
# #         <span>📱 Mobile Ready</span>
# #     </div>
# # </div>
# # """, unsafe_allow_html=True)



# # app.py
# """
# LoanFlow AI - Bilingual (English/Hindi) professional UI
# Simplified & cleaned from your latest version; preserves features:
#  - eKYC (ID + selfie) with blur detection
#  - Credit Story Engine (mock/Gemini)
#  - EMI calculation & polished offer card
#  - Repayment setup
#  - Offline queue simulation
#  - Voice (STT) and TTS (when available)
#  - Language selector (English / Hindi) with automatic translation of AI outputs
# """

# import os
# import time
# import json
# import random
# import hashlib
# import threading
# from io import BytesIO
# from datetime import datetime

# import streamlit as st
# from PIL import Image
# import numpy as np
# import cv2
# from dotenv import load_dotenv

# # Optional voice libs
# try:
#     import speech_recognition as sr
#     import pyttsx3
#     SPEECH_ENABLED = True
# except Exception:
#     SPEECH_ENABLED = False

# # Optional Gemini (GenAI)
# GENAI_AVAILABLE = False
# genai = None
# try:
#     import google.generativeai as genai_lib
#     genai = genai_lib
#     GENAI_AVAILABLE = True
# except Exception:
#     genai = None
#     GENAI_AVAILABLE = False

# # Load .env
# load_dotenv()
# GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""

# if GENAI_AVAILABLE and GEMINI_API_KEY:
#     try:
#         genai.configure(api_key=GEMINI_API_KEY)
#     except Exception:
#         # non-fatal; translation & ai calls will fallback
#         pass

# USE_MOCK_AI = not (GENAI_AVAILABLE and GEMINI_API_KEY)

# # ---------- LOCALES (only English & Hindi) ----------
# LOCALES = {
#     "English": {
#         "app_title": "LoanFlow AI",
#         "app_subtitle": "Smart Lending — faster, fairer",
#         "start_application": "Start Application",
#         "consent_text": "We need your consent to analyze your data to prefill the application.",
#         "give_consent": "Give Consent",
#         "step_kyc": "Identity Verification",
#         "upload_id": "Upload ID (Aadhaar / PAN / Passport)",
#         "upload_selfie": "Upload Selfie",
#         "verify_identity": "Verify Identity",
#         "blurry_warning": "Image looks blurry. Retake in good light.",
#         "kyc_success": "Identity verified successfully.",
#         "step_income": "Income Capture",
#         "paste_sms": "Paste consented bank SMS messages (one per line)",
#         "analyze_income": "Analyze Income",
#         "analysis_failed": "Analysis failed. Try again.",
#         "step_loan": "Loan Configuration",
#         "loan_amount": "Loan Amount (₹)",
#         "tenure_months": "Tenure (months)",
#         "interest_rate": "Annual Interest Rate (%)",
#         "generate_offer": "Generate Offer",
#         "accept_offer": "Accept Offer",
#         "offer_accepted": "Offer accepted — proceed to repayment setup.",
#         "step_repay": "Repayment Setup",
#         "choose_repayment": "Choose Repayment Method",
#         "setup_upi": "Setup UPI AutoPay",
#         "setup_nach": "Setup NACH Mandate",
#         "offline_toggle": "Simulate Offline (queue ops)",
#         "process_queue": "Process Queue (simulate sync)",
#         "queue_empty": "Queue empty",
#         "play_kfs": "Play KFS (TTS)",
#         "language_label": "Language",
#         "assistant": "Assistant",
#         "ask_placeholder": "Ask about loan eligibility, EMI, documents...",
#         "send_question": "Send",
#         "clear_chat": "Clear Chat",
#         "listening": "Listening...",
#         "processing": "Processing...",
#         "voice_chat": "Voice Chat",
#         "enable_tts": "Enable AI Speech",
#         "stop_all": "Stop Audio",
#     },
#     "Hindi": {
#         "app_title": "लोनफ्लो एआई",
#         "app_subtitle": "स्मार्ट लेंडिंग — तेज़, निष्पक्ष",
#         "start_application": "आवेदन प्रारंभ करें",
#         "consent_text": "हम आपका डेटा विश्लेषण करने के लिए सहमति चाहते हैं ताकि आवेदन भरा जा सके।",
#         "give_consent": "सहमति दें",
#         "step_kyc": "पहचान सत्यापन",
#         "upload_id": "आईडी अपलोड करें (Aadhaar / PAN / Passport)",
#         "upload_selfie": "सेल्फी अपलोड करें",
#         "verify_identity": "पहचान सत्यापित करें",
#         "blurry_warning": "छवि धुंधली दिख रही है। अच्छी रोशनी में फिर से लें।",
#         "kyc_success": "पहचान सफलतापूर्वक सत्यापित हुई।",
#         "step_income": "आय कैप्चर",
#         "paste_sms": "सहमति प्राप्त बैंक SMS चिपकाएँ (प्रति पंक्ति एक)",
#         "analyze_income": "आय का विश्लेषण करें",
#         "analysis_failed": "विश्लेषण विफल। कृपया पुनः प्रयास करें।",
#         "step_loan": "लोन कॉन्फ़िगरेशन",
#         "loan_amount": "लोन राशि (₹)",
#         "tenure_months": "अवधि (महिने)",
#         "interest_rate": "वार्षिक ब्याज (%)",
#         "generate_offer": "ऑफ़र बनाएँ",
#         "accept_offer": "ऑफ़र स्वीकार करें",
#         "offer_accepted": "ऑफ़र स्वीकार किया गया — भुगतान सेटअप करें।",
#         "step_repay": "भुगतान सेटअप",
#         "choose_repayment": "भुगतान विधि चुनें",
#         "setup_upi": "UPI AutoPay सेट करें",
#         "setup_nach": "NACH मेंडेट सेट करें",
#         "offline_toggle": "ऑफ़लाइन सिमुलेट (क्यू ऑप्स)",
#         "process_queue": "क्यू प्रोसेस करें (सिंक सिमुलेशन)",
#         "queue_empty": "क्यू खाली है",
#         "play_kfs": "KFS चलाएँ (TTS)",
#         "language_label": "भाषा",
#         "assistant": "सहायक",
#         "ask_placeholder": "लोन योग्यता, EMI, दस्तावेज़ आदि पूछें...",
#         "send_question": "भेजें",
#         "clear_chat": "चैट साफ़ करें",
#         "listening": "सुन रहा हूँ...",
#         "processing": "प्रोसेसिंग...",
#         "voice_chat": "वॉइस चैट",
#         "enable_tts": "AI स्पीच सक्षम करें",
#         "stop_all": "सभी ऑडियो रोकें",
#     }
# }

# # helper to get localized text
# def L(key, lang):
#     return LOCALES.get(lang, LOCALES["English"]).get(key, key)

# # ---------- UI CSS (glassmorphism simplified) ----------
# st.set_page_config(page_title="LoanFlow AI", layout="centered", page_icon="🚀")
# st.markdown(
#     """
#     <style>
#         @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
#         * { font-family: 'Inter', sans-serif; }
#         .block { max-width: 760px; margin: 20px auto; padding: 18px; border-radius: 14px;
#                  background: rgba(255,255,255,0.06); backdrop-filter: blur(8px);
#                  border: 1px solid rgba(255,255,255,0.06); }
#         .header { text-align: center; color: white; padding: 18px; border-radius: 12px;
#                   background: linear-gradient(90deg, rgba(255,255,255,0.06), rgba(255,255,255,0.02)); }
#         .small-muted { color: rgba(255,255,255,0.7); font-size: 0.95rem; }
#         .offer { background: linear-gradient(135deg,#667eea,#764ba2); color:white; padding:16px; border-radius:12px; }
#         .metric { background: rgba(255,255,255,0.06); padding:12px; border-radius:8px; }
#         .stButton>button { background: linear-gradient(135deg,#667eea,#764ba2); color:white; border-radius:10px; }
#     </style>
#     """,
#     unsafe_allow_html=True,
# )

# # ---------- Session State Initialization ----------
# def init_state():
#     defaults = {
#         "language": "English",
#         "consent": False,
#         "id_document": None,
#         "selfie": None,
#         "kyc_ok": False,
#         "sms_blob": "",
#         "credit_analysis": None,
#         "loan_offer": None,
#         "offline": False,
#         "queue": [],
#         "chat_history": [],
#         "voice_recording": False,
#         "ai_speaking": False
#     }
#     for k, v in defaults.items():
#         if k not in st.session_state:
#             st.session_state[k] = v

# init_state()

# # ---------- Utilities ----------
# def detect_blur(image_bytes, threshold=100.0):
#     try:
#         arr = np.frombuffer(image_bytes, np.uint8)
#         img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
#         if img is None:
#             return True
#         var = cv2.Laplacian(img, cv2.CV_64F).var()
#         return var < threshold
#     except Exception:
#         return True

# def enqueue(op_type, payload):
#     op = {
#         "id": hashlib.sha256(f"{time.time()}-{random.random()}".encode()).hexdigest()[:10],
#         "type": op_type,
#         "payload": payload,
#         "attempts": 0,
#         "status": "queued"
#     }
#     st.session_state.queue.append(op)

# def process_queue_sim():
#     if not st.session_state.queue:
#         st.info(L("queue_empty", st.session_state.language))
#         return
#     progress = st.progress(0)
#     total = len(st.session_state.queue)
#     for idx, op in enumerate(list(st.session_state.queue)):
#         op["attempts"] += 1
#         time.sleep(0.3)
#         # Simulate network success depending on offline flag
#         success_chance = 0.9 if not st.session_state.offline else 0.3
#         if random.random() < success_chance:
#             op["status"] = "committed"
#             st.session_state.queue.remove(op)
#         else:
#             op["status"] = "retrying"
#         progress.progress(int(((idx + 1) / total) * 100))
#     st.success("Sync attempt finished.")

# # ---------- AI helpers (credit analysis + translation) ----------
# def mock_credit_engine(sms_text):
#     # Basic heuristic parse for INR amounts
#     import re
#     lines = [l for l in sms_text.splitlines() if l.strip()]
#     incomes = []
#     expenses = []
#     amt_re = re.compile(r"(?:₹|INR|Rs\.?)\s*([\d,]+(?:\.\d+)?)", re.IGNORECASE)
#     for l in lines:
#         m = amt_re.search(l)
#         if m:
#             v = float(m.group(1).replace(",", ""))
#             if any(w in l.lower() for w in ["credit", "credited", "salary", "deposit"]):
#                 incomes.append(v)
#             elif any(w in l.lower() for w in ["debit", "debited", "paid", "emi", "withdraw"]):
#                 expenses.append(v)
#             else:
#                 # heuristic: >0 treat as income if words like credited else expense
#                 incomes.append(v) if "credit" in l.lower() else expenses.append(v)
#     avg_income = sum(incomes) / len(incomes) if incomes else 0
#     total_exp = sum(expenses)
#     stability = min(1.0, (len(incomes) / max(1, len(lines))) + random.uniform(0, 0.2))
#     narrative = f"Detected {len(incomes)} income entries. Avg income ₹{round(avg_income):,}. Obligations ~₹{int(total_exp):,}."
#     return {
#         "average_income": round(avg_income, 2),
#         "total_expenses": round(total_exp, 2),
#         "income_frequency": len(incomes),
#         "expense_frequency": len(expenses),
#         "income_stability_score": round(stability, 2),
#         "credit_narrative": narrative,
#         "risk_factors": [],
#         "positive_indicators": []
#     }

# def call_credit_engine(sms_text, lang):
#     # If Gemini available call it (attempt) otherwise mock
#     if USE_MOCK_AI:
#         return mock_credit_engine(sms_text)
#     try:
#         # Use genai client if available
#         model = genai.GenerativeModel("gemini-2.0-flash") if hasattr(genai, "GenerativeModel") else None
#         if model is None:
#             return mock_credit_engine(sms_text)
#         prompt = f"""
# You are a financial assistant. Analyze the following SMS messages and return a JSON object with:
# average_income (float), total_expenses (float), income_frequency (int), expense_frequency (int),
# income_stability_score (0-1), credit_narrative (short text), risk_factors (list), positive_indicators (list).

# SMS:
# {sms_text}
# Respond only with JSON.
# """
#         resp = model.generate_content(prompt)
#         text = getattr(resp, "text", None) or str(resp)
#         # extract JSON block
#         start = text.find("{")
#         end = text.rfind("}") + 1
#         if start != -1 and end > start:
#             raw = text[start:end]
#             return json.loads(raw)
#         return {"raw_response": text}
#     except Exception:
#         return mock_credit_engine(sms_text)

# def translate_text(text, target_lang):
#     """
#     Translate `text` into target_lang ('English' or 'Hindi').
#     If Gemini available attempt translation; otherwise prefix fallback.
#     """
#     if not text:
#         return text
#     if target_lang == "English":
#         return text
#     if target_lang == "Hindi":
#         # Try real translation via genai if available
#         if not USE_MOCK_AI:
#             try:
#                 model = genai.GenerativeModel("gemini-2.0-flash") if hasattr(genai, "GenerativeModel") else None
#                 if model:
#                     prompt = f"Translate the following into Hindi (concise, user-facing):\n\n{text}"
#                     resp = model.generate_content(prompt)
#                     t = getattr(resp, "text", None) or str(resp)
#                     # return raw text (best effort)
#                     return t.strip()
#             except Exception:
#                 pass
#         # fallback simple prefix (safe)
#         return "अनुवाद: " + text
#     return text

# # ---------- EMI helper ----------
# def calculate_emi(principal, annual_rate, months, processing_fee_percent=2.0):
#     monthly_rate = annual_rate / 12 / 100
#     if months <= 0:
#         return None
#     if monthly_rate == 0:
#         emi = principal / months
#     else:
#         emi = principal * monthly_rate * (1 + monthly_rate) ** months / ((1 + monthly_rate) ** months - 1)
#     processing_fee = max(principal * (processing_fee_percent / 100), 500)
#     total_interest = emi * months - principal
#     total_payable = emi * months + processing_fee
#     return {
#         "emi": round(emi, 2),
#         "processing_fee": round(processing_fee, 2),
#         "total_interest": round(total_interest, 2),
#         "total_payable": round(total_payable, 2)
#     }

# # ---------- TTS Engine (pyttsx3) ----------
# class TTSEngine:
#     def __init__(self):
#         self.available = False
#         self.engine = None
#         if SPEECH_ENABLED:
#             try:
#                 self.engine = pyttsx3.init()
#                 self.available = True
#             except Exception:
#                 self.available = False

#     def speak(self, text, lang_code="en"):
#         if not self.available:
#             return False
#         try:
#             # best-effort choose voice containing language code
#             for v in self.engine.getProperty("voices"):
#                 if lang_code.lower() in v.id.lower():
#                     self.engine.setProperty("voice", v.id)
#                     break
#             self.engine.setProperty("rate", 150)
#             def run_say():
#                 self.engine.say(text)
#                 self.engine.runAndWait()
#             t = threading.Thread(target=run_say, daemon=True)
#             t.start()
#             return True
#         except Exception:
#             return False

# tts = TTSEngine()

# # ---------- Top header with language selector ----------
# col1, col2 = st.columns([3, 1])
# with col1:
#     st.markdown(f"<div class='header'><h2 style='margin:6px 0;color:white'>{LOCALES[st.session_state.language]['app_title']}</h2><div class='small-muted'>{LOCALES[st.session_state.language]['app_subtitle']}</div></div>", unsafe_allow_html=True)

# with col2:
#     # Top-right language selector (English / Hindi)
#     lang = st.selectbox("", options=["English", "Hindi"], index=["English", "Hindi"].index(st.session_state.language), key="lang_select")
#     if lang != st.session_state.language:
#         st.session_state.language = lang
#         # no rerun here; UI updates because we read localized strings dynamically

# st.markdown("<div class='block'>", unsafe_allow_html=True)

# # ---------- Consent ----------
# if not st.session_state.consent:
#     st.subheader(L("start_application", st.session_state.language))
#     st.info(L("consent_text", st.session_state.language))
#     if st.button(L("give_consent", st.session_state.language)):
#         st.session_state.consent = True
#         st.success("✅ " + ("Consent recorded." if st.session_state.language == "English" else "✅ सहमति रिकॉर्ड की गई।"))
#         st.rerun()

# # ---------- Steps UI (Apply flow) ----------
# st.markdown(f"### 1. {L('step_kyc', st.session_state.language)}")
# col1, col2 = st.columns(2)

# with col1:
#     id_file = st.file_uploader(L("upload_id", st.session_state.language), type=["jpg", "jpeg", "png"], key="id_uploader")
#     if id_file:
#         st.session_state.id_document = id_file.getvalue()
#         st.image(id_file, width=220, caption="ID Preview" if st.session_state.language == "English" else "आईडी प्रीव्यू")

# with col2:
#     selfie_file = st.file_uploader(L("upload_selfie", st.session_state.language), type=["jpg", "jpeg", "png"], key="selfie_uploader")
#     if selfie_file:
#         st.session_state.selfie = selfie_file.getvalue()
#         st.image(selfie_file, width=160, caption="Selfie" if st.session_state.language == "English" else "सेल्फी")

# if st.button(L("verify_identity", st.session_state.language)):
#     if not st.session_state.selfie:
#         st.error("Upload selfie first." if st.session_state.language == "English" else "कृपया पहले सेल्फी अपलोड करें।")
#     elif detect_blur(st.session_state.selfie):
#         st.warning(L("blurry_warning", st.session_state.language))
#     else:
#         time.sleep(1.2)
#         st.session_state.kyc_ok = True
#         st.success(L("kyc_success", st.session_state.language))
#         # enqueue kyc upload op
#         sid = hashlib.sha256(st.session_state.id_document).hexdigest()[:10] if st.session_state.id_document else "no-id"
#         sself = hashlib.sha256(st.session_state.selfie).hexdigest()[:10] if st.session_state.selfie else "no-selfie"
#         enqueue("kyc_upload", {"id_hash": sid, "selfie_hash": sself})

# st.markdown("---")
# # Income analysis step
# st.markdown(f"### 2. {L('step_income', st.session_state.language)}")
# st.info(L("paste_sms", st.session_state.language))
# sms_text = st.text_area("", value=st.session_state.sms_blob, height=140, placeholder=("Example:\nSalary credited ₹30,000 on 01-Jan" if st.session_state.language == "English" else "उदाहरण:\nSalary credited ₹30,000 on 01-Jan"))

# if st.button(L("analyze_income", st.session_state.language)):
#     if not sms_text.strip():
#         st.error("Provide SMS data." if st.session_state.language == "English" else "कृपया SMS डेटा दें।")
#     else:
#         st.session_state.sms_blob = sms_text
#         with st.spinner(L("processing", st.session_state.language)):
#             analysis = call_credit_engine(sms_text, st.session_state.language)
#             st.session_state.credit_analysis = analysis
#             enqueue("credit_analysis", analysis)
#             if "error" in analysis:
#                 st.error(L("analysis_failed", st.session_state.language))
#             else:
#                 # Translate narrative if needed
#                 narrative = analysis.get("credit_narrative", "")
#                 narrative_trans = translate_text(narrative, st.session_state.language)
#                 st.success(("Analysis complete" if st.session_state.language == "English" else "विश्लेषण पूर्ण"))
#                 c1, c2, c3 = st.columns(3)
#                 with c1:
#                     st.metric("Avg Income", f"₹{analysis.get('average_income', 0):,.0f}")
#                 with c2:
#                     st.metric("Expenses", f"₹{analysis.get('total_expenses', 0):,.0f}")
#                 with c3:
#                     stability = analysis.get("income_stability_score", 0)
#                     st.metric("Stability", f"{stability:.0%}")
#                 st.write("— " + narrative_trans)

# st.markdown("---")
# # Loan configuration step
# st.markdown(f"### 3. {L('step_loan', st.session_state.language)}")
# col1, col2, col3 = st.columns([1.5, 1, 1])

# with col1:
#     loan_amt = st.number_input(L("loan_amount", st.session_state.language), min_value=1000, max_value=2000000, value=25000, step=500)
# with col2:
#     tenure = st.selectbox(L("tenure_months", st.session_state.language), options=[6, 12, 18, 24, 36, 48], index=1)
# with col3:
#     rate = st.slider(L("interest_rate", st.session_state.language), min_value=5.0, max_value=30.0, value=14.5, step=0.25)

# if st.button(L("generate_offer", st.session_state.language)):
#     emi_info = calculate_emi(loan_amt, rate, tenure)
#     if emi_info:
#         offer = {
#             "principal": loan_amt,
#             "tenure": tenure,
#             "rate": rate,
#             **emi_info
#         }
#         st.session_state.loan_offer = offer
#         enqueue("offer_shown", offer)
#         st.success("Offer computed." if st.session_state.language == "English" else "ऑफ़र निकाला गया।")
#         # Offer card
#         st.markdown(f"""
#         <div class="offer">
#             <div style="display:flex;justify-content:space-between;align-items:center;">
#                 <div><strong style="font-size:1.2rem">₹{offer['principal']:,}</strong><div class="small-muted">for {offer['tenure']} months • {offer['rate']}% APR</div></div>
#                 <div style="font-size:1.2rem">EMI <strong>₹{offer['emi']:,}</strong></div>
#             </div>
#             <div style="margin-top:8px; font-size:0.95rem;">
#                 Processing fee: ₹{offer['processing_fee']:,} • Total interest: ₹{offer['total_interest']:,}
#             </div>
#         </div>
#         """, unsafe_allow_html=True)

# if st.session_state.loan_offer:
#     if st.button(L("accept_offer", st.session_state.language)):
#         enqueue("accept_offer", st.session_state.loan_offer)
#         st.success(L("offer_accepted", st.session_state.language))
#         st.balloons()

# st.markdown("---")
# # Repayment setup
# st.markdown(f"### 4. {L('step_repay', st.session_state.language)}")
# if not st.session_state.loan_offer:
#     st.info("Please generate and accept an offer first." if st.session_state.language == "English" else "कृपया पहले ऑफ़र बनाएं और स्वीकार करें।")
# else:
#     st.markdown(L("choose_repayment", st.session_state.language))
#     method = st.selectbox("", ["UPI AutoPay", "Bank Auto-Debit (NACH)", "Manual Payment"] if st.session_state.language == "English" else ["UPI AutoPay", "बैंक ऑटो-डेबिट (NACH)", "मैनुअल भुगतान"])
#     if method:
#         if "UPI" in method:
#             upi = st.text_input("UPI ID", placeholder="yourname@bank")
#             if st.button(L("setup_upi", st.session_state.language)):
#                 if upi:
#                     enqueue("setup_upi", {"upi": upi})
#                     st.success("UPI AutoPay setup requested." if st.session_state.language == "English" else "UPI AutoPay सेटअप अनुरोधित।")
#                 else:
#                     st.error("Enter UPI ID." if st.session_state.language == "English" else "UPI ID दर्ज करें।")
#         elif "NACH" in method or "बैंक" in method:
#             acc = st.text_input("Account Number")
#             ifsc = st.text_input("IFSC")
#             if st.button(L("setup_nach", st.session_state.language)):
#                 if acc and ifsc:
#                     enqueue("setup_nach", {"acc": acc, "ifsc": ifsc})
#                     st.success("NACH mandate initiated." if st.session_state.language == "English" else "NACH मेन्डेट आरम्भ किया गया।")
#                 else:
#                     st.error("Fill bank details." if st.session_state.language == "English" else "बैंक विवरण भरें।")
#         else:
#             if st.button("Mark Manual"):
#                 enqueue("manual_payment", {"note": "manual selected"})
#                 st.success("Marked manual payment." if st.session_state.language == "English" else "मैनुअल भुगतान चिह्नित किया गया।")

# st.markdown("---")
# # Offline / queue
# st.markdown("### ⚙️ " + L("offline_toggle", st.session_state.language))
# st.checkbox("", value=st.session_state.offline, key="offline_check", on_change=lambda: st.session_state.__setitem__("offline", not st.session_state.offline))
# st.write(f"Offline = {st.session_state.offline}")
# st.markdown("**Queued operations**")
# if st.session_state.queue:
#     for q in st.session_state.queue:
#         st.write(f"- {q['id']} | {q['type']} | attempts: {q['attempts']} | {q['status']}")
# else:
#     st.info(L("queue_empty", st.session_state.language))
# if st.button(L("process_queue", st.session_state.language)):
#     process_queue_sim()

# st.markdown("---")
# # Assistant panel (text + voice)
# st.markdown(f"### {L('assistant', st.session_state.language)}")
# cols = st.columns([3,1])
# with cols[0]:
#     question = st.text_area("", height=80, placeholder=L("ask_placeholder", st.session_state.language))
# with cols[1]:
#     if SPEECH_ENABLED:
#         if st.button(L("voice_chat", st.session_state.language)):
#             st.session_state.voice_recording = True
#         if st.button(L("enable_tts", st.session_state.language)):
#             st.session_state.ai_speaking = not st.session_state.ai_speaking
#             st.info("AI speech enabled." if st.session_state.ai_speaking else "AI speech disabled.")
#         if st.button(L("stop_all", st.session_state.language)):
#             st.session_state.voice_recording = False
#             st.session_state.ai_speaking = False

# if st.session_state.voice_recording and SPEECH_ENABLED:
#     st.info(L("listening", st.session_state.language))
#     try:
#         r = sr.Recognizer()
#         with sr.Microphone() as source:
#             r.adjust_for_ambient_noise(source, duration=0.6)
#             audio = r.listen(source, timeout=6, phrase_time_limit=12)
#             try:
#                 lang_code = "hi-IN" if st.session_state.language == "Hindi" else "en-US"
#                 text = r.recognize_google(audio, language=lang_code)
#                 st.session_state.chat_history.append(("user", text, datetime.now().strftime("%H:%M")))
#                 # process via mock/gemini
#                 ai_resp = None
#                 if USE_MOCK_AI:
#                     ai_resp = {"response": f"(mock) I heard: {text}"}
#                 else:
#                     try:
#                         model = genai.GenerativeModel("gemini-2.0-flash")
#                         prompt = f"You are a helpful loan assistant. Reply concisely in {st.session_state.language}.\nUser: {text}"
#                         resp = model.generate_content(prompt)
#                         ai_resp = {"response": getattr(resp, "text", str(resp))}
#                     except Exception:
#                         ai_resp = {"response": "(fallback) Sorry, can't reach AI service."}
#                 resp_text = ai_resp.get("response", "")
#                 # translate if required
#                 resp_to_show = translate_text(resp_text, st.session_state.language)
#                 st.session_state.chat_history.append(("assistant", resp_to_show, datetime.now().strftime("%H:%M")))
#                 if st.session_state.ai_speaking and tts.available:
#                     tts.speak(resp_to_show, lang_code.split("-")[0])
#             except sr.UnknownValueError:
#                 st.error("Could not understand audio.")
#     except Exception as e:
#         st.error(f"Voice input error: {e}")
#     finally:
#         st.session_state.voice_recording = False

# # Text question submit
# col1, col2 = st.columns([3,1])
# with col2:
#     if st.button(L("send_question", st.session_state.language)):
#         if question.strip():
#             st.session_state.chat_history.append(("user", question.strip(), datetime.now().strftime("%H:%M")))
#             # call AI (mock or Gemini)
#             if USE_MOCK_AI:
#                 ai_answer = {"response": f"(mock) You asked: {question.strip()}"}
#             else:
#                 try:
#                     model = genai.GenerativeModel("gemini-2.0-flash")
#                     prompt = f"You are a helpful loan assistant. Reply concisely in {st.session_state.language}.\nUser: {question.strip()}"
#                     resp = model.generate_content(prompt)
#                     ai_answer = {"response": getattr(resp, "text", str(resp))}
#                 except Exception:
#                     ai_answer = {"response": "(fallback) AI currently unavailable."}
#             display_text = translate_text(ai_answer.get("response", ""), st.session_state.language)
#             st.session_state.chat_history.append(("assistant", display_text, datetime.now().strftime("%H:%M")))
#             # TTS speak if enabled
#             if st.session_state.ai_speaking and tts.available:
#                 lang_code = "hi" if st.session_state.language == "Hindi" else "en"
#                 tts.speak(display_text, lang_code)
#         else:
#             st.warning("Please enter a question." if st.session_state.language == "English" else "कृपया एक प्रश्न दर्ज करें।")

# with col1:
#     if st.button(L("clear_chat", st.session_state.language)):
#         st.session_state.chat_history = []

# # Show recent chat
# if st.session_state.chat_history:
#     st.markdown("#### Conversation")
#     for who, msg, ts in st.session_state.chat_history[-8:]:
#         if who == "user":
#             st.markdown(f"> **You ({ts})**: {msg}")
#         else:
#             st.markdown(f"> **Assistant ({ts})**: {msg}")

# st.markdown("</div>", unsafe_allow_html=True)


import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

genai.configure(api_key=GEMINI_API_KEY)

# --- FastAPI App Initialization ---
app = FastAPI(
    title="SaralLoan AI Assistant API",
    description="API for the conversational loan application assistant.",
    version="1.0.0"
)

# CORS (Cross-Origin Resource Sharing) configuration to allow frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# --- Pydantic Models for Data Validation ---
class LoanApplicationState(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = None
    mobile_number: Optional[str] = None
    loan_amount: Optional[float] = None
    loan_purpose: Optional[str] = None

class ChatRequest(BaseModel):
    user_message: str
    current_state: LoanApplicationState

# --- Gemini Model Configuration ---
# System prompt to define the AI's persona, goal, and output format
SYSTEM_PROMPT = """
You are 'SaralLoan Sahayak', a friendly and patient loan assistant for rural and semi-urban Indian users.
Your primary goal is to fill out a loan application by having a natural conversation.

**Your Instructions:**
1.  **Be Conversational:** Do not sound like a robot. Use simple, encouraging language.
2.  **One Question at a Time:** Ask only one question at a time to avoid overwhelming the user.
3.  **Analyze User Input:** Carefully analyze the user's message to extract information for the application form. Users might provide more than one piece of information at once.
4.  **Manage the Form State:** You will be given the current state of the loan application. Your task is to fill in the missing fields.
5.  **Strict JSON Output:** You MUST respond with a JSON object. This is not optional. The JSON should have two keys:
    - `updated_state`: A JSON object representing the loan application with any new information filled in.
    - `ai_response`: A string containing the next question or a confirmation message you want to say to the user.

**Loan Application Fields to Fill:**
- `full_name` (string)
- `age` (integer)
- `mobile_number` (string, 10 digits)
- `loan_amount` (float)
- `loan_purpose` (string, e.g., "for farming", "for shop", "for education")

**Conversation Flow Example:**
- If a field is empty, ask a question to fill it.
- Once a field is filled, confirm it and ask for the next one.
- If the user provides multiple details, fill them all and ask for the next missing one.
- When all fields are filled, your `ai_response` should be a concluding message like "Great! Your application is complete. We will review it and get back to you shortly."

**Start the conversation by greeting the user and asking for their full name.**
"""

generation_config = {
  "temperature": 0.7,
  "top_p": 1,
  "top_k": 1,
  "max_output_tokens": 2048,
}

model = genai.GenerativeModel(
    model_name="gemini-1.5-flash-latest",
    generation_config=generation_config,
    system_instruction=SYSTEM_PROMPT
)

# --- API Endpoint ---
@app.post("/chat")
async def handle_chat(request: ChatRequest):
    """
    Handles the conversational logic for the loan application.
    """
    try:
        # Construct the prompt for Gemini
        prompt = f"""
        Current application state: {request.current_state.model_dump_json()}
        User's latest message: "{request.user_message}"

        Based on the user's message, update the state and formulate your next response.
        Provide your output in the required JSON format.
        """

        response = model.generate_content(prompt)
        
        # Clean the response to get a valid JSON object
        # Gemini sometimes wraps its JSON output in ```json ... ```
        cleaned_response_text = response.text.strip().replace("```json", "").replace("```", "").strip()
        
        # Parse the JSON response from the model
        response_data = json.loads(cleaned_response_text)

        # Validate the received data
        updated_state_data = response_data.get("updated_state", {})
        ai_response_text = response_data.get("ai_response", "I am not sure how to respond to that. Could you please clarify?")

        return {
            "updated_state": updated_state_data,
            "ai_response": ai_response_text
        }

    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="AI response was not valid JSON.")
    except Exception as e:
        print(f"An error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An internal error occurred: {e}")

@app.get("/")
def read_root():
    return {"message": "SaralLoan AI Assistant Backend is running."}