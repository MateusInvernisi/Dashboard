import streamlit as st
from servicos.auth import is_authenticated

st.set_page_config(page_title="Dashboard Hospitalar Analítico", page_icon="📊", layout="wide")

home = st.Page("pages/Home.py", title="Bem Vindo")
privadas = [
    st.Page("pages/Indicadores_Gestao.py", title="Indicadores Gestao"),
    st.Page("pages/Indicadores_Paciente.py", title="Indicadores Paciente"),
]

if is_authenticated():
    nav = st.navigation({"app": [home, *privadas]})
else:
    nav = st.navigation({"app": [home]})

nav.run()
