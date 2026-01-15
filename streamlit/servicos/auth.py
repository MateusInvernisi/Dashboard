import requests
import streamlit as st

API_BASE = st.secrets.get("API_BASE", "http://127.0.0.1:8000")

def is_authenticated() -> bool:
    return bool(st.session_state.get("token"))

def headers_auth():
    tok = st.session_state.get("token")
    return {"Authorization": f"Bearer {tok}"} if tok else {}

def login(username: str, password: str) -> bool:
    username = (username or "").strip()
    password = (password or "").strip()
    if not username or not password:
        st.session_state["last_error"] = "Informe usuário e senha."
        return False

    url = f"{API_BASE}/auth/login"
    try:
        r = requests.post(url, json={"username": username, "password": password}, timeout=10)
    except Exception as e:
        st.session_state["last_error"] = f"Falha ao conectar em {url}: {e}"
        return False

    # DEBUG: guardar última resposta (status + corpo)
    st.session_state["last_login_status"] = r.status_code
    st.session_state["last_login_text"] = r.text

    if r.status_code == 200:
        data = r.json()
        st.session_state["token"] = data.get("access_token")
        # opcional: carrega /auth/me
        try:
            me = requests.get(f"{API_BASE}/auth/me", headers=headers_auth(), timeout=10)
            if me.ok:
                st.session_state["user"] = me.json()
        except Exception:
            pass
        st.session_state.pop("last_error", None)
        return True

    st.session_state["last_error"] = f"Erro {r.status_code}: {r.text}"
    return False

def logout():
    for k in ("token", "user"):
        st.session_state.pop(k, None)
    st.rerun()

def ensure_login():
    if not is_authenticated():
        st.rerun()
