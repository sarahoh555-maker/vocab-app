import streamlit as st
import pandas as pd
import random
import re
import os  # 파일을 다루기 위해 필요한 도구
from datetime import datetime
from io import BytesIO
from gtts import gTTS

# -----------------------------------------------------------------------------
# 1. 초기 설정 및 데이터베이스 연결
# -----------------------------------------------------------------------------
st.set_page_config(page_title="중등 영단어 마스터 (멀티미디어)", layout="wide")

# 학습 이력을 저장할 파일 이름 (이 파일이 선생님 컴퓨터 폴더에 자동으로 생깁니다)
HISTORY_FILE = "quiz_history.csv"

def load_data_from_sheet():
    """
    구글 시트에서 문제 데이터를 가져옵니다.
    """
    try:
        conn = st.connection("gsheets", type="streamlit_gsheets.GSheetsConnection")
        df = conn.read()
        return df
    except Exception:
        return pd.DataFrame({
            "영어단어": ["participate", "environment", "predict", "benefit", "audience"],
            "한글뜻": ["참여하다", "환경", "예측하다", "이익/혜택", "청중/관객"],
            "예문": [
                "Did you participate in the school festival?",
                "We must protect the environment for the future.",
                "It is hard to predict the weather tomorrow.",
                "Reading books brings many benefits to us.",
                "The audience clapped their hands loudly."
            ],
            "이미지URL": [
                "https://images.unsplash.com/photo-1511632765486-a01980e01a18?w=400&q=80", 
                "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=400&q=80",
                "https://images.unsplash.com/photo-1530908295418-a12e326966ba?w=400&q=80",
                "", 
                "https://images.unsplash.com/photo-1501386761106-1dc377f81e15?w=400&q=80"
            ]
        })

# -----------------------------------------------------------------------------
# 2. 기능 함수들 (저장 기능 추가됨)
# -----------------------------------------------------------------------------
def save_result_to_file(record):
    """
    학생의 퀴즈 결과를 파일(csv)에 영구 저장하는 함수입니다.
    """
    # 저장할 데이터 프레임 만들기
    new_df = pd.DataFrame([record])
    
    # 파일이 없으면 새로 만들고, 있으면 뒤에 이어 붙이기(append)
    if not os.path.exists(HISTORY_FILE):
        new_df.to_csv(HISTORY_FILE, index=False, encoding='utf-8-sig')
    else:
        new_df.to_csv(HISTORY_FILE, mode='a', header=False, index=False, encoding='utf-8-sig')

def load_history_from_file():
    """
    파일에 저장된 학습 기록을 불러오는 함수입니다.
    """
    if os.path.exists(HISTORY_FILE):
        return pd.read_csv(HISTORY_FILE)
    else:
        return pd.DataFrame() # 기록이 없으면 빈 표 반환

def create_blank_sentence(word, sentence):
    if pd.isna(word) or pd.isna(sentence):
        return sentence
    pattern = re.compile(re.escape(word), re.IGNORECASE)
    return pattern.sub("_______", sentence)

def text_to_speech(text):
    try:
        tts = gTTS(text=text, lang='en')
        fp = BytesIO()
        tts.write_to_fp(fp)
        return fp
    except Exception:
        return None

# -----------------------------------------------------------------------------
# 3. 앱 화면 구성
# -----------------------------------------------------------------------------
if 'vocab_db' not in st.session_state:
    st.session_state.vocab_db = load_data_from_sheet()
if 'current_q' not in st.session_state:
    st.session_state.current_q = None

st.title("🎧 보면서 듣는 영단어장 (Multimedia)")
st.markdown("### 눈으로 보고, 귀로 듣고, 문맥으로 이해하는 입체 학습")

tab1, tab2 = st.tabs(["📝 학생용: 멀티미디어 퀴즈", "👨‍🏫 교사용: 데이터 관리"])

# --- [Tab 1] 학생용 퀴즈 ---
with tab1:
    st.info("이름을 입력하고 '새로운 문제 받기'를 눌러보세요!")
    student_name = st.text_input("이름을 입력하세요", placeholder="예: 김철수")
    
    if student_name:
        st.divider()
        if st.button("새로운 문제 받기", use_container_width=True) or st.session_state.current_q is None:
            random_row = st.session_state.vocab_db.sample(1).iloc[0]
            st.session_state.current_q = random_row

        if st.session_state.current_q is not None:
            q_word = str(st.session_state.current_q['영어단어']).strip()
            a_meaning = str(st.session_state.current_q['한글뜻']).strip()
            origin_sentence = str(st.session_state.current_q['예문']).strip()
            img_url = str(st.session_state.current_q['이미지URL']).strip()
            
            masked_sentence = create_blank_sentence(q_word, origin_sentence)
            
            col1, col2 = st.columns([1.5, 1])
            
            with col1:
                st.subheader(f"💡 뜻: {a_meaning}")
                st.warning(f"📖 예문: {masked_sentence}")
                
                if st.button("🔊 단어만 듣기 (힌트)"):
                    sound = text_to_speech(q_word)
                    if sound:
                        st.audio(sound, format='audio/mp3')

                with st.form(key='quiz_form'):
                    user_input = st.text_input("정답 입력", key="ans")
                    submit_btn = st.form_submit_button("확인", use_container_width=True)
                    
                    if submit_btn:
                        if user_input.strip().lower() == q_word.lower():
                            st.success("🎉 정답입니다!")
                            st.markdown(f"**완성된 문장:** {origin_sentence}")
                            
                            st.markdown("---")
                            st.caption("👂 완성된 문장을 들어보세요:")
                            full_sound = text_to_speech(origin_sentence)
                            if full_sound:
                                st.audio(full_sound, format='audio/mp3') 
                            
                            result = "정답"
                            st.balloons()
                        else:
                            st.error("😅 다시 생각해보세요!")
                            result = "오답"
                        
                        # [핵심 수정] 결과를 파일에 영구 저장
                        record = {
                            "시간": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "이름": student_name,
                            "단어": q_word,
                            "결과": result
                        }
                        save_result_to_file(record)

            with col2:
                default_img = "https://images.unsplash.com/photo-1457369804613-52c61a468e7d?w=400&q=80"
                if img_url == "" or img_url.lower() == "nan":
                    st.image(default_img, caption="이미지를 상상해보세요!", use_container_width=True)
                    st.info("💡 힌트 이미지가 없는 단어입니다.")
                else:
                    try:
                        st.image(img_url, caption="힌트 이미지", use_container_width=True)
                    except:
                        st.image(default_img, caption="이미지 로딩 실패", use_container_width=True)

# --- [Tab 2] 교사용 관리 ---
with tab2:
    st.header("관리자 페이지")
    password = st.text_input("비밀번호", type="password") # 비밀번호 입력 변수 분리
    
    if password == "1234":
        st.success("관리자 모드 접속 성공")
        
        # [핵심 수정] 파일에서 저장된 기록을 불러옴
        df_history = load_history_from_file()
        
        if not df_history.empty:
            st.markdown(f"### 📋 총 {len(df_history)}건의 학습 기록이 있습니다.")
            st.dataframe(df_history, use_container_width=True)
            
            # 다운로드 버튼
            csv = df_history.to_csv(index=False).encode('utf-8-sig')
            st.download_button("엑셀(CSV)로 다운로드", csv, "quiz_result.csv", "text/csv")
        else:
            st.info("아직 저장된 학습 기록이 없습니다. 학생들이 퀴즈를 풀면 여기에 나타납니다.")