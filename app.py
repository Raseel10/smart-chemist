import io
import time
from google import genai
from pypdf import PdfReader
import requests
import streamlit as st

# إعدادات الصفحة
st.set_page_config(
    page_title="كيميائي الذكي",
    page_icon="🧪",
    layout="centered",
)

# تنسيق بصري مخصص لتحسين الواجهة والألوان
st.markdown(
    """
    <div style="
        background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 55%, #14b8a6 100%);
        padding: 24px 28px;
        border-radius: 18px;
        color: #ffffff;
        box-shadow: 0 10px 25px rgba(14, 165, 233, 0.22);
        border: 1px solid rgba(255, 255, 255, 0.28);
        margin-bottom: 18px;
        text-align: right;
        direction: rtl;
    ">
        <div style="
            display: inline-block;
            background: rgba(255, 255, 255, 0.2);
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            margin-bottom: 10px;
        ">
            🔬 المنصة التفاعلية للكيمياء   
        </div>
        <h1 style="
            margin: 0 0 6px 0;
            font-size: 2rem;
            font-weight: 800;
            color: #ffffff;
        ">
            🧪 كيميائي الذكي
        </h1>
        <p style="
            margin: 0;
            font-size: 1rem;
            color: rgba(255, 255, 255, 0.95);
            line-height: 1.6;
        ">
            مساعدك الذكي لجلسات الشرح العلاجي والإثرائي والتدريب والتقييم وفق مقررات الكيمياء.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# جلب مفتاح الـ API من Streamlit Secrets
API_KEY = st.secrets["GEMINI_API_KEY"]
client = genai.Client(api_key=API_KEY)

# ==========================================
# ضعي هنا روابط التحميل المباشر من Google Drive لكل ملف
# صيغة الرابط المباشر:
# https://drive.google.com/uc?export=download&id=معرف_الملف_هنا
# ==========================================
PDF_FILES = {
    "الاول الثانوي - الجزء الأول": "https://drive.google.com/uc?export=download&id=1EmctKR_tGoWL4gRVdQhFhrFdqm4op9BA",
    "الاول الثانوي - الجزء الثاني": "https://drive.google.com/uc?export=download&id=1jz-pz8re5R0oYnJAHC3UhRMoe4bTVlry",
    "الثاني الثانوي (ترم 1) - الجزء الأول": "https://drive.google.com/uc?export=download&id=1-NwwSzCIiSkz3B4iLIOPUUiQ9_99pWJp",
    "الثاني الثانوي (ترم 1) - الجزء الثاني": "https://drive.google.com/uc?export=download&id=1RDqoBeWOy7zkyYP7JsW163z7k8Sdxfcn",
    "الثاني الثانوي (ترم 2)": "https://drive.google.com/uc?export=download&id=15czPGBi9g_6vfT7q77RV3vXU0WJcF5yU",
    "الثالث الثانوي": "https://drive.google.com/uc?export=download&id=1W2PhJFgl52M2HlOp7H47aiesNqAbKECo",
}


@st.cache_data(show_spinner=False)
def download_pdf_bytes(url: str, file_label: str) -> bytes:
  """تحميل ملف PDF من الرابط المباشر والتحقق من أنه ملف PDF سليم."""
  if not url or "ضع_معرف_الملف_هنا" in url:
    raise ValueError(f"لم يتم وضع رابط صحيح للملف: {file_label}")

  response = requests.get(url, timeout=60)
  response.raise_for_status()

  if not response.content.startswith(b"%PDF"):
    raise ValueError(
        f"الرابط الخاص بـ ({file_label}) لم يُرجع ملف PDF مباشر؛ تأكدي من صلاحية المشاركة (أي شخص لديه الرابط - مشاهد)."
    )

  return response.content


@st.cache_data
def load_full_pdf(grade_name, term_name=None):
  """قراءة جميع صفحات الكتب أو الأجزاء المطابقة من الروابط وتخزينها في الذاكرة المؤقتة."""
  matching_files = []

  for f in sorted(PDF_FILES.keys()):
    if grade_name == "الصف الأول الثانوي" and ("اولى" in f or "اول" in f):
      matching_files.append(f)
    elif grade_name == "الصف الثالث الثانوي" and "ثالث" in f:
      matching_files.append(f)
    elif grade_name == "الصف الثاني الثانوي":
      if term_name == "الفصل الدراسي الأول" and (
          "ثاني" in f
          and (
              "ترم1" in f
              or "الأول" in f
              or "اول" in f
              or "الجزء_الاول" in f
              or "الجزء_الثاني" in f
          )
      ):
        matching_files.append(f)
      elif term_name == "الفصل الدراسي الثاني" and (
          "ثاني" in f
          and ("ترم2" in f or "الثاني" in f or "ثان" in f)
          and "الجزء_الثاني" not in f
      ):
        matching_files.append(f)

  if not matching_files:
    return None, "لم يتم العثور على ملف PDF يطابق الصف والفصل في قائمة الروابط."

  pages_text = []
  try:
    for target_file in matching_files:
      pdf_bytes = download_pdf_bytes(PDF_FILES[target_file], target_file)
      reader = PdfReader(io.BytesIO(pdf_bytes))
      for idx, page in enumerate(reader.pages):
        extracted = page.extract_text()
        if extracted and extracted.strip():
          pages_text.append((f"{target_file} - ص{idx + 1}", extracted))

    if not pages_text:
      return None, "الملفات فارغة أو لا تحتوي على نص قابل للاستخراج."

    return pages_text, None
  except Exception as e:
    return None, f"خطأ في قراءة ملف الـ PDF من الرابط: {e}"


def extract_relevant_context(pages_text, topic, max_chars=7000):
  """البحث عن الصفحات الأكثر ارتباطاً بموضوع الدرس في كامل الكتاب."""
  keywords = [word.strip() for word in topic.split() if len(word.strip()) > 2]
  matched_sections = []

  for page_label, text in pages_text:
    score = 0
    if topic in text:
      score += 5
    for kw in keywords:
      if kw in text:
        score += 1
    if score > 0:
      matched_sections.append((score, page_label, text))

  # ترتيب الصفحات حسب الأكثر تطابقاً مع عنوان الدرس
  matched_sections.sort(key=lambda x: x[0], reverse=True)

  selected_text = ""
  if matched_sections:
    for _, page_label, text in matched_sections:
      chunk = f"\n--- [من الكتاب - {page_label}] ---\n{text}\n"
      if len(selected_text) + len(chunk) <= max_chars:
        selected_text += chunk
      else:
        break
  else:
    # في حال عدم العثور على تطابق حرفي، نأخذ عينة من صفحات الكتاب
    for page_label, text in pages_text[:10]:
      chunk = f"\n--- [{page_label}] ---\n{text}\n"
      if len(selected_text) + len(chunk) <= max_chars:
        selected_text += chunk

  return selected_text


def ask_gemini_with_retry(prompt):
  """إرسال الطلب إلى Gemini مع إعادة المحاولة التلقائية عند الضغط المؤقت (503)."""
  wait_seconds = [3, 6, 9]
  for attempt, delay in enumerate(wait_seconds):
    try:
      response = client.models.generate_content(
          model="gemini-3.5-flash-lite",
          contents=prompt,
      )
      return response.text
    except Exception as api_err:
      err_text = str(api_err)
      if (
          "503" in err_text or "UNAVAILABLE" in err_text
      ) and attempt < len(wait_seconds) - 1:
        time.sleep(delay)
        continue
      raise api_err


# ترويسة التطبيق

# إعداد بيانات الجلسة
with st.container(border=True):
  st.subheader("📋 إعداد الجلسة التعليمية")
  col1, col2 = st.columns(2)

  with col1:
    grade = st.selectbox(
        "الصف الدراسي:",
        [
            "اختر الصف...",
            "الصف الأول الثانوي",
            "الصف الثاني الثانوي",
            "الصف الثالث الثانوي",
        ],
    )

    term = None
    if grade == "الصف الثاني الثانوي":
      term = st.selectbox(
          "الفصل الدراسي:",
          ["الفصل الدراسي الأول", "الفصل الدراسي الثاني"],
      )

    path = st.radio(
        "المسار التعليمي:",
        [
            "المسار العلاجي (تبسيط وتدرج في المفاهيم)",
            "المسار الإثرائي (تعمق وتطبيقات متقدمة)",
        ],
    )

  with col2:
    topic = st.text_input(
        "موضوع الدرس:",
        placeholder="مثال: الضوء وطاقة الكم، الجدول الدوري، الرابطة الأيونية",
    )

    action = st.selectbox(
        "وضع التعلم المطلوب:",
        [
            "شرح الدرس ومفاهيمه",
            "تدريب تفاعلي",
            "اختبار تقييمي",
        ],
    )

  col_btn1, col_btn2 = st.columns([2, 1])
  with col_btn1:
    start_clicked = st.button(
        "🚀 ابدئي الجلسة التعليمية", use_container_width=True
    )
  with col_btn2:
    if st.button("🗑️ مسح المحادثة", use_container_width=True):
      st.session_state["messages"] = []
      st.rerun()

if start_clicked:
  if grade == "اختر الصف..." or not topic.strip():
    st.warning("⚠️ الرجاء اختيار الصف الدراسي وكتابة اسم الدرس أولاً.")
  else:
    with st.spinner("جاري البحث في صفحات الكتاب وتجهيز الجلسة..."):
      pages_text, error_message = load_full_pdf(grade, term)
      if pages_text:
        relevant_context = extract_relevant_context(pages_text, topic.strip())
        st.session_state["session_started"] = True
        st.session_state["topic"] = topic.strip()
        st.session_state["path"] = path
        st.session_state["grade"] = grade
        st.session_state["term"] = term
        st.session_state["action"] = action
        st.session_state["relevant_context"] = relevant_context
        st.session_state["messages"] = []

        # رسالة ترحيبية تلقائية حسب وضع التعلم المختار
        initial_request = {
            "شرح الدرس ومفاهيمه": (
                f"قدّم لي شرحاً منظماً وشاملاً لدرس ({topic}) مع أبرز المفاهيم"
                " والقوانين."
            ),
            "تدريب تفاعلي": (
                f"ابدأ معي تدريباً تفاعلياً حول درس ({topic}): اطرح عليّ سؤالاً"
                " أو مسألة واحدة فقط الآن وانتظر إجابتي قبل الانتقال للسؤال"
                " التالي."
            ),
            "اختبار تقييمي": (
                f"أعدّ لي اختباراً تقييمياً قصيراً من 4 أسئلة متنوعة (اختيار"
                f" من متعدد ومسألة/تفسير علمي) حول درس ({topic}) دون عرض"
                " الإجابات النموذجية الآن، وانتظر إجاباتي لتصحيحها."
            ),
        }[action]

        st.session_state["pending_initial_prompt"] = initial_request
      else:
        st.error(f"❌ تعذر قراءة الكتاب: {error_message}")

# منطقة الدردشة التفاعلية المستمرة
if st.session_state.get("session_started", False):
  st.divider()
  term_label = (
      f" - {st.session_state.get('term')}"
      if st.session_state.get("term")
      else ""
  )
  st.info(
      f"📚 **الدرس الحالي:** {st.session_state.get('topic')} | "
      f"**الصف:** {st.session_state.get('grade')}{term_label} | "
      f"**الوضع:** {st.session_state.get('action')}"
  )

  # عرض سجل المحادثة السابق
  for msg in st.session_state.get("messages", []):
    with st.chat_message(
        msg["role"], avatar="👩‍🔬" if msg["role"] == "user" else "🧪"
    ):
      st.markdown(msg["content"])

  # معالجة الطلب الأول التلقائي أو رسالة جديدة من الطالبة
  user_input = st.chat_input(
      "اكتبي سؤالكِ، أو إجابتكِ على التدريب، أو اطلبي تلخيصاً..."
  )
  prompt_to_send = st.session_state.pop("pending_initial_prompt", None) or user_input

  if prompt_to_send:
    st.session_state["messages"].append(
        {"role": "user", "content": prompt_to_send}
    )
    with st.chat_message("user", avatar="👩‍🔬"):
      st.markdown(prompt_to_send)

    with st.chat_message("assistant", avatar="🧪"):
      with st.spinner("كيميائي الذكي يجهّز الرد..."):
        try:
          # بناء سياق المحادثة السابقة للحفاظ على تسلسل الحوار
          history_text = ""
          for m in st.session_state["messages"][-6:]:
            speaker = "الطالبة" if m["role"] == "user" else "كيميائي الذكي"
            history_text += f"{speaker}: {m['content']}\n"

          full_prompt = f"""
أنت معلم كيمياء ذكي متخصص في المناهج السعودية.
بيانات الجلسة:
- الصف: {st.session_state.get('grade')}
- الدرس: {st.session_state.get('topic')}
- المسار التعليمي: {st.session_state.get('path')}
- وضع التعلم الحالي: {st.session_state.get('action')}

مقتطفات ذات صلة من كتاب الكيمياء المدرسي:
{st.session_state.get('relevant_context', '')}

سجل المحادثة الأخيرة:
{history_text}

تعليمات مهمة:
1. التزم بمحتوى الكتاب المدرسي المرفق والمنهج السعودي، وتجاهل مقدمات الكتاب غير العلمية.
2. إذا كان المسار (علاجياً)، بسّط الفكرة بأمثلة حياتية وتدرّج خطوة بخطوة. وإذا كان (إثرائياً)، أضف ربطاً أعمق وتحديات علمية.
3. إذا كان الوضع (تدريباً تفاعلياً)، قيّم إجابة الطالبة السابقة أولاً ثم أعطها سؤالاً واحداً جديداً فقط.
4. إذا كان الوضع (اختباراً تقييمياً) وأرسلت الطالبة إجاباتها، صحّح كل سؤال مع التوضيح واعطها درجة من 10.
5. استخدم تنسيق Markdown الواضح والرموز والمعادلات الكيميائية بشكل منسق.
"""
          reply = ask_gemini_with_retry(full_prompt)
          st.markdown(reply)
          st.session_state["messages"].append(
              {"role": "assistant", "content": reply}
          )
        except Exception as e:
          st.error(
              "⚠️ الخادم مزدحم حالياً أو حدث خطأ مؤقت في الاتصال. جرّبي إرسال"
              f" رسالتكِ مرة أخرى.\n\nالتفاصيل: {e}"
          )

st.markdown("---")
st.caption(
    "​كيميائي الذكي 🧪 | من المختبر تبدأ الاكتشافات، ومن طموحكِ يبدأ الإبداع✨"
)