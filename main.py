import os
from datetime import datetime, date

import pandas as pd
import streamlit as st

# ---------- 기본 설정 ----------
st.set_page_config(
    page_title="QR 출석부",
    page_icon="📋",
    layout="centered",
)

st.title("📋 QR 출석부 웹앱")
st.write(
    """
입장할 때 한 번, 퇴장할 때 한 번 **QR 코드를 스캔**해서  
출입 시간을 자동으로 기록하는 출석부입니다.
"""
)

DATA_FILE = "attendance_log.csv"  # 같은 폴더에 저장될 CSV 파일 이름


# ---------- 초기 로딩 함수 ----------
def load_data() -> pd.DataFrame:
    """CSV 파일 로드. 없으면 새로 생성."""
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            expected_cols = {"code", "direction", "timestamp"}
            if not expected_cols.issubset(df.columns):
                raise ValueError("CSV 구조가 이상함")
            return df
        except Exception:
            st.warning("데이터 파일 구조가 손상되어 새로 시작합니다.")

    return pd.DataFrame(columns=["code", "direction", "timestamp"])


def save_data(df: pd.DataFrame):
    df.to_csv(DATA_FILE, index=False)


def init_session_state():
    if "attendance_df" not in st.session_state:
        st.session_state["attendance_df"] = load_data()


init_session_state()


# ---------- 사이드바 ----------
st.sidebar.header("⚙️ 관리 메뉴")
show_raw = st.sidebar.checkbox("전체 로그 보기", value=False)

if st.sidebar.button("❌ 오늘 기록 삭제"):
    df = st.session_state["attendance_df"]
    if df.empty:
        st.sidebar.info("삭제할 데이터 없음")
    else:
        today_str = date.today().strftime("%Y-%m-%d")
        mask = ~df["timestamp"].astype(str).str.startswith(today_str)
        st.session_state["attendance_df"] = df[mask].reset_index(drop=True)
        save_data(st.session_state["attendance_df"])
        st.sidebar.success("완료!")


# ---------- 입력 영역 ----------
st.subheader("📌 출입 기록")

direction = st.radio("입장 / 퇴장 선택", ("입장", "퇴장"))

qr_code = st.text_input(
    "QR 코드를 스캔하세요",
    placeholder="스캔기 포커스 후 QR 스캔",
)

if st.button("기록하기"):
    code = qr_code.strip()
    if code == "":
        st.warning("QR 코드가 비어 있습니다.")
    else:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_row = {"code": code, "direction": direction, "timestamp": now}

        st.session_state["attendance_df"] = pd.concat(
            [st.session_state["attendance_df"], pd.DataFrame([new_row])],
            ignore_index=True,
        )
        save_data(st.session_state["attendance_df"])

        st.success(f"{direction} 완료! (코드: {code}, 시간: {now})")
        st.experimental_rerun()


# ---------- 현황 ----------
st.markdown("---")
st.subheader("📊 출석 현황")

df = st.session_state["attendance_df"].copy()

if df.empty:
    st.info("기록 없음")
else:
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    selected_date = st.date_input("날짜 선택", value=date.today())
    mask = df["timestamp"].dt.date == selected_date
    day_df = df[mask].sort_values("timestamp")

    if day_df.empty:
        st.info("선택한 날짜에 기록 없음")
    else:
        st.write(f"**{selected_date} 출석 로그 ({len(day_df)}건)**")
        st.dataframe(day_df, use_container_width=True)

        # 요약
        summary_list = []
        for code, group in day_df.groupby("code"):
            first_in = group[group["direction"] == "입장"]["timestamp"]
            last_out = group[group["direction"] == "퇴장"]["timestamp"]

            summary_list.append({
                "code": code,
                "첫 입장": first_in.min() if not first_in.empty else None,
                "마지막 퇴장": last_out.max() if not last_out.empty else None,
                "총 기록 수": len(group),
            })

        summary_df = pd.DataFrame(summary_list)
        st.markdown("### 요약표")
        st.dataframe(summary_df, use_container_width=True)

        csv_data = day_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="💾 CSV 다운로드",
            data=csv_data,
            file_name=f"attendance_{selected_date}.csv",
            mime="text/csv",
        )

if show_raw:
    st.markdown("---")
    st.subheader("📑 전체 로그")
    st.dataframe(df, use_container_width=True)

st.caption(
    "Made with ❤️ using Streamlit — 깃허브에 올리고 Streamlit Cloud에서 배포해보세요!"
)
