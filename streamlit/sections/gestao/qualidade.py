import streamlit as st
# Não precisamos mais importar 'caixa_kpi', pois vamos recriar
# a funcionalidade dentro da própria função.

def render_qualidade(kpi: dict):
    
    # --- 1. Injetar o CSS para o card pastel ---
    # Define o estilo do nosso card. Você pode mudar a cor em 'background-color'.
    # #f0f8ff (AliceBlue) é um bom tom pastel.
    card_style = """
    <style>
    .kpi-card {
        background-color: #f0f8ff; /* Cor pastel (AliceBlue) */
        border-radius: 10px;        /* Bordas arredondadas */
        padding: 16px;              /* Espaçamento interno */
        border: 1px solid #dbe9f7;  /* Borda sutil */
        box-shadow: 0 4px 6px rgba(0,0,0,0.04); /* Sombra suave */
    }
    /* Ajuste para o st.metric não ter fundo próprio dentro do card */
    .kpi-card [data-testid="stMetric"] {
        background-color: transparent;
        border: none;
        padding: 0;
    }
    </style>
    """
    st.markdown(card_style, unsafe_allow_html=True)

    # --- Título principal da seção ---
    st.markdown("## 🛡️ Segurança & Qualidade")
    
    st.caption("""
        * **Mortalidade:** Percentual de óbitos em relação ao total de saídas da unidade.
        * **Readmissão ≤48h:** Percentual de pacientes que retornaram à UTI em 48h após a alta.
        * **Reintubação ≤48h:** Percentual de pacientes que precisaram ser intubados novamente em 48h após a extubação.
        """)
    
    geral = (kpi.get("geral") or {})
    mort  = (geral.get("mortalidade") or {})
    readm = (geral.get("readmissao_48h") or {})
    reint = (geral.get("reintubacao_48h") or {})

    c1, c2, c3 = st.columns(3)

    # --- Coluna 1: Mortalidade ---
    with c1:        
        st.markdown("#### Mortalidade")
        st.metric("Taxa", f"{float(mort.get('taxa') or 0):.0%}")
        
        # 3. Adicionar os números absolutos DENTRO do card
        st.markdown(f"**Óbitos:** {int(mort.get('obitos') or 0)}")
        st.markdown(f"**Saídas:** {int(mort.get('saidas') or 0)}")
        
        st.markdown('</div>', unsafe_allow_html=True) # Fecha o div do card

    # --- Coluna 2: Readmissão ---
    with c2:
        st.markdown("#### Readmissão ≤48h")
        st.metric("Taxa", f"{float(readm.get('taxa') or 0):.0%}")
        st.markdown(f"**≤48h:** {int(readm.get('readmissoes') or 0)}")
        st.markdown(f"**Altas:** {int(readm.get('altas') or 0)}")
        
        st.markdown('</div>', unsafe_allow_html=True)

    # --- Coluna 3: Reintubação ---
    with c3:
        st.markdown("#### Reintubação ≤48h")
        st.metric("Taxa", f"{float(reint.get('taxa') or 0):.0%}")
        st.markdown(f"**≤48h:** {int(reint.get('reintubacoes') or 0)}")
        st.markdown(f"**Extubações:** {int(reint.get('extubacoes') or 0)}")
        
        st.markdown('</div>', unsafe_allow_html=True)
