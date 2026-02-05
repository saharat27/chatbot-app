import streamlit as st
import google.generativeai as genai
import os
import json
import uuid
from datetime import datetime

# ============ ตั้งค่า Gemini ============
genai.configure(api_key='AIzaSyDYrCp7fXQgJuHGe6eDdpP88pvWVFd-_Us')
model = genai.GenerativeModel('models/gemini-2.5-flash')

# โฟลเดอร์เก็บแชท
CHAT_DIR = "chats"
os.makedirs(CHAT_DIR, exist_ok=True)

# ============ ฟังก์ชัน LLM Response ============
def get_response(messages):
    """เรียกใช้ Gemini"""
    try:
        # เตรียม system prompt
        system_prompt = "คุณเป็นผู้ช่วยตอบคำถามได้ทุกอย่างแต่มีนิสัยน่ารักและเป็นมิตร"
        
        # รวมข้อความทั้งหมด
        full_prompt = system_prompt + "\n\n"
        for msg in messages:
            role = "ผู้ใช้" if msg["role"] == "user" else "ผู้ช่วย"
            full_prompt += f"{role}: {msg['content']}\n"
        
        # เรียก Gemini
        response = model.generate_content(full_prompt)
        return response.text
        
    except Exception as e:
        return f"❌ เกิดข้อผิดพลาด: {str(e)}\n\nกรุณาตรวจสอบ API Key"

# ============ ฟังก์ชันจัดการแชท ============
def load_chat(chat_id):
    """โหลดแชทเก่า"""
    filepath = f"{CHAT_DIR}/{chat_id}.json"
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def save_chat(chat_id, chat_history):
    """เซฟแชท"""
    with open(f"{CHAT_DIR}/{chat_id}.json", "w", encoding="utf-8") as f:
        json.dump(chat_history, f, ensure_ascii=False, indent=2)

def list_chats():
    """แสดงรายการแชทที่เคยสร้าง"""
    chats = [f[:-5] for f in os.listdir(CHAT_DIR) if f.endswith(".json")]
    return sorted(chats, reverse=True)

def delete_chat(chat_id):
    """ลบแชท"""
    filepath = f"{CHAT_DIR}/{chat_id}.json"
    if os.path.exists(filepath):
        os.remove(filepath)

# ============ กำหนดค่าเริ่มต้น Session State ============
if "chat_id" not in st.session_state:
    st.session_state.chat_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

# ============ กำหนด Page Config ============
st.set_page_config(
    page_title="Pearry Bot",
    page_icon="🐔",
    layout="wide"
)

# ============ Sidebar - ประวัติการสนทนา ============
with st.sidebar:
    st.title("📝 ประวัติการสนทนา")
    
    # ปุ่มสร้างแชทใหม่
    if st.button("➕ สร้างแชทใหม่", use_container_width=True):
        st.session_state.chat_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()
    
    st.divider()
    
    # แสดงรายการแชทเก่า
    st.subheader("แชทที่บันทึกไว้")
    
    chat_ids = list_chats()
    
    if len(chat_ids) == 0:
        st.info("ยังไม่มีแชทที่บันทึกไว้")
    else:
        for cid in chat_ids:
            chat_data = load_chat(cid)
            
            # สร้าง preview
            if chat_data:
                first_msg = next((msg["content"] for msg in chat_data if msg["role"] == "user"), "")
                preview = first_msg[:30] + "..." if len(first_msg) > 30 else first_msg or "แชทว่าง"
            else:
                preview = "แชทว่าง"
            
            # แสดงแชทในแถวเดียว
            col1, col2 = st.columns([4, 1])
            
            with col1:
                if st.button(f"💬 {preview}", key=f"load_{cid}", use_container_width=True):
                    st.session_state.chat_id = cid
                    st.session_state.messages = load_chat(cid)
                    st.rerun()
            
            with col2:
                if st.button("🗑️", key=f"del_{cid}"):
                    delete_chat(cid)
                    if st.session_state.chat_id == cid:
                        st.session_state.chat_id = str(uuid.uuid4())
                        st.session_state.messages = []
                    st.rerun()
    
    st.divider()
    
    # ข้อมูลเพิ่มเติม
    st.caption(f"💾 แชททั้งหมด: {len(chat_ids)}")
    st.caption(f"🆔 ID ปัจจุบัน: {st.session_state.chat_id[:8]}...")

# ============ หน้าหลัก - แสดงบทสนทนา ============
st.title("Pearry Bot chicken")
st.caption("พัฒนาด้วย Google Gemini AI")

# แสดงบทสนทนาเก่า
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# รับข้อความใหม่
prompt = st.chat_input("พิมพ์ข้อความ...")

if prompt:
    # แสดงข้อความของผู้ใช้
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # เพิ่มข้อความของผู้ใช้เข้า session state
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # เรียกใช้ AI
    with st.chat_message("assistant"):
        with st.spinner("กำลังคิด... 🤔"):
            response = get_response(st.session_state.messages)
        st.markdown(response)
    
    # เพิ่มคำตอบของ AI เข้า session state
    st.session_state.messages.append({"role": "assistant", "content": response})
    
    # บันทึกแชท
    save_chat(st.session_state.chat_id, st.session_state.messages)
    
    st.rerun()

# ============ แสดงข้อมูลเพิ่มเติม ============
if len(st.session_state.messages) == 0:
    st.info("👋 สวัสดี! ยินดีต้อนรับสู่ Chatbot ลองพิมพ์ข้อความเพื่อเริ่มสนทนากันเลย")
    
    # แสดงตัวอย่างคำถาม
    st.subheader("💡 ตัวอย่างคำถาม:")
    
    example_questions = [
        "สวัสดี คุณชื่ออะไร?",
        "เล่าเรื่องตลกให้ฟังหน่อย",
        "Python คืออะไร?",
        "แนะนำหนังสือดีๆ หน่อย"
    ]
    
    cols = st.columns(2)
    for idx, question in enumerate(example_questions):
        with cols[idx % 2]:
            if st.button(question, key=f"example_{idx}"):
                st.session_state.messages.append({"role": "user", "content": question})
                
                with st.spinner("กำลังคิด... 🤔"):
                    response = get_response(st.session_state.messages)
                
                st.session_state.messages.append({"role": "assistant", "content": response})
                save_chat(st.session_state.chat_id, st.session_state.messages)

                st.rerun()
