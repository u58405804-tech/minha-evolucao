from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import auth
import database as db
import gamificacao as gam

db.criar_tabelas()
db.criar_tabela_anotacoes()
db.criar_colunas_prazo()
db.criar_tabela_recorrentes()
from pathlib import Path

st.set_page_config(
    page_title="Fokus",
    page_icon=str(Path(__file__).parent / "icone.png"),
    layout="wide",
)

components.html(
    """<script>
    const doc = window.parent.document;
    const url = "https://raw.githubusercontent.com/u58405804-tech/minha-evolucao/main/icone.png";
    ["icon", "apple-touch-icon"].forEach(rel => {
      doc.head.querySelectorAll('link[rel="' + rel + '"]').forEach(e => e.remove());
      const l = doc.createElement("link");
      l.rel = rel; l.href = url; l.sizes = "512x512";
      doc.head.appendChild(l);
    });
    </script>""",
    height=0,
)
import base64
import time

if "splash_visto" not in st.session_state:
    st.session_state["splash_visto"] = True
    _img = base64.b64encode((Path(__file__).parent / "icone.png").read_bytes()).decode()
    _splash = st.empty()
    _splash.markdown(
        f"""<div style="position:fixed;inset:0;background:#0D0D0D;z-index:9999999;
        display:flex;flex-direction:column;align-items:center;justify-content:center;">
        <img src="data:image/png;base64,{_img}" style="width:170px;height:170px;border-radius:36px;">
        <div style="color:#F5F5F5;margin-top:1.2rem;font-weight:600;font-size:1.1rem;">Fokus</div>
        </div>""",
        unsafe_allow_html=True,
    )
    time.sleep(2)
    _splash.empty()

# ---------------- MANTER CONECTADO ----------------
COOKIE = "me_token"


def iniciar_sessao(uid, lembrar):
    st.session_state["usuario_id"] = uid
    if lembrar:
        token = auth.gerar_token()
        db.criar_sessao(uid, auth.hash_token(token))
        st.session_state["_gravar_cookie"] = token
        st.session_state["_token_atual"] = token


if "usuario_id" not in st.session_state:
    _tk = st.context.cookies.get(COOKIE)
    if _tk:
        _uid_cookie = db.buscar_sessao(auth.hash_token(_tk))
        if _uid_cookie:
            st.session_state["usuario_id"] = _uid_cookie

# ---------------- LOGIN E CADASTRO ----------------
if "usuario_id" not in st.session_state:
    if st.session_state.pop("_limpar_cookie", False):
        components.html(
            '<script>window.parent.document.cookie = "me_token=; max-age=0; path=/; SameSite=Lax; Secure";</script>',
            height=0,
        )
    st.markdown(
        """
        <style>
        .stApp { background: #0D0D0D; color: #F5F5F5; }
        header[data-testid="stHeader"] { background: transparent; }
        .stApp label, .stApp p, .stApp h2 { color: #F5F5F5; }
        .stApp input { background: #161616 !important; color: #F5F5F5 !important; }
        div[data-baseweb="input"] { background: #161616 !important;
                                    border-color: #262626 !important; }
        button[data-testid="stBaseButton-primaryFormSubmit"] {
            background: #E86C24; border: none; color: #0D0D0D; font-weight: 600; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    _espaco = st.empty()
    with _espaco.container():
        _, centro, _ = st.columns([1, 1.6, 1])
    with centro:
        st.markdown("## Fokus")
        aba_entrar, aba_criar = st.tabs(["Entrar", "Criar conta"])

        with aba_entrar:
            with st.form("form_login"):
                login = st.text_input("Usuário")
                senha = st.text_input("Senha", type="password")
                lembrar = st.checkbox("Manter conectado", value=True)
                if st.form_submit_button("Entrar", type="primary"):
                    u = db.buscar_usuario(login.strip().lower())
                    if u and auth.verificar_senha(senha, u["senha_hash"]):
                        iniciar_sessao(u["id"], lembrar)
                    if u and auth.verificar_senha(senha, u["senha_hash"]):
                        _espaco.empty()
                        iniciar_sessao(u["id"], lembrar)
                        st.rerun()
                        st.rerun()
                    else:
                        st.error("Usuário ou senha incorretos.")

        with aba_criar:
            with st.form("form_cadastro"):
                novo_login = st.text_input("Usuário (letras minúsculas, números e _)")
                nome_exibicao = st.text_input("Como quer ser chamado?")
                senha1 = st.text_input("Senha", type="password")
                senha2 = st.text_input("Repita a senha", type="password")
                if st.form_submit_button("Criar conta", type="primary"):
                    novo_login = novo_login.strip().lower()
                    erro = auth.validar_cadastro(novo_login, senha1, senha2)
                    if erro:
                        st.error(erro)
                    elif db.buscar_usuario(novo_login):
                        st.error("Esse usuário já existe.")
                    else:
                        primeiro = db.contar_usuarios() == 0
                        novo_id = db.criar_usuario(novo_login, auth.gerar_hash(senha1))
                        st.session_state["usuario_id"] = novo_id
                        if primeiro:
                            db.adotar_dados_antigos(novo_id)  # herda seus dados atuais
                        db.salvar_config("nome_usuario",
                                         nome_exibicao.strip() or novo_login)
                        st.rerun()
    st.stop()  # sem login, nada abaixo é executado

if "_gravar_cookie" in st.session_state:
    _t = st.session_state.pop("_gravar_cookie")
    components.html(
        f'<script>window.parent.document.cookie = "{COOKIE}={_t}; max-age=2592000; path=/; SameSite=Lax; Secure";</script>',
        height=0,
    )

# ---------------- TEMAS E CONFIGURAÇÃO ----------------
TEMAS = {
    "Caverna": {"bg": "#0D0D0D", "card": "#161616", "borda": "#262626"},
    "Grafite": {"bg": "#17181B", "card": "#202226", "borda": "#31343A"},
}
VISUAL_PADRAO = {
    "cor_destaque": "#E86C24", "tema": "Caverna",
    "notas_colunas": "1",       # 1 ou 2 colunas
    "notas_ordem": "recentes",  # recentes ou antigas
    "notas_agrupar": "sim",     # agrupar por data (só com 1 coluna)
}

cfg = {**gam.PADRAO, **VISUAL_PADRAO, **db.obter_config()}
tema = TEMAS.get(cfg["tema"], TEMAS["Caverna"])
cor = cfg["cor_destaque"]

hoje_d = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
hoje = hoje_d.isoformat()
ORDEM_PRIORIDADE = {"alta": 0, "média": 1, "baixa": 2}
DIAS_SEMANA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def hex_rgba(hex_cor, alfa):
    h = hex_cor.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alfa})"


CSS = """
<style>
.stApp { background: %BG%; color: #F5F5F5; }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
.block-container { max-width: 1000px; padding-top: 2.2rem; padding-bottom: 3rem; }
h1, h2, h3, p, span, label, div { font-family: "Inter", "Segoe UI", sans-serif; }
section[data-testid="stSidebar"] { background: %CARD%; border-right: 1px solid %BORDA%; }
.avatar {
    width: 54px; height: 54px; border-radius: 50%; background: %BG%;
    border: 1px solid %BORDA%; color: %COR%; font-weight: 700; font-size: 1.3rem;
    display: flex; align-items: center; justify-content: center; margin: 0.5rem 0 0.6rem 0;
}
.handle { color: #A0A0A0; font-size: 0.8rem; letter-spacing: 0.12em; margin-bottom: 1.6rem; }
[class*="st-key-nav_"] button {
    background: transparent; border: 1px solid transparent; color: #A0A0A0;
    border-radius: 10px; justify-content: flex-start; padding: 0.55rem 0.9rem;
}
[class*="st-key-nav_"] button:hover { color: #F5F5F5; border-color: %BORDA%; }
.card, [class*="st-key-card_"] {
    background: %CARD%; border: 1px solid %BORDA%; border-radius: 16px;
    padding: 1.4rem 1.6rem; margin-bottom: 1.2rem;
}
.titulo-card { color: #A0A0A0; font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase; margin-bottom: 0.9rem; }
.topo { display: flex; align-items: center; gap: 1.4rem; }
.barra-wrap { flex: 1; }
.barra-info { display: flex; justify-content: space-between; color: #A0A0A0; font-size: 0.8rem; margin-bottom: 0.45rem; }
.trilho { height: 10px; background: %BG%; border: 1px solid %BORDA%; border-radius: 999px; overflow: hidden; }
.preenche { height: 100%; background: %COR%; border-radius: 999px; }
.nivel { font-size: 1.15rem; font-weight: 700; color: #F5F5F5; white-space: nowrap; }
.streak { font-size: 1.05rem; color: %COR%; font-weight: 600; white-space: nowrap; }
.tarefa { color: #F5F5F5; font-size: 1rem; }
.tarefa-feita { color: #A0A0A0; text-decoration: line-through; font-size: 1rem; }
.xp-tag { background: %BG%; border: 1px solid %BORDA%; color: %COR%; border-radius: 999px; padding: 2px 10px; font-size: 0.75rem; white-space: nowrap; }
[class*="st-key-chk_"] button {
    width: 28px; height: 28px; min-height: 28px; padding: 0;
    border-radius: 8px; background: transparent; border: 2px solid #3A3A3A; color: transparent;
}
[class*="st-key-chk_"] button:hover { border-color: %COR%; background: %COR_SUAVE%; }
[class*="st-key-ok_"] button, [class*="st-key-ok_"] button:disabled {
    width: 28px; height: 28px; min-height: 28px; padding: 0; border-radius: 8px;
    background: %COR%; border: 2px solid %COR%; color: %BG%; opacity: 1; font-weight: 700;
}
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: %COR%; border: none; color: #0D0D0D; font-weight: 600; border-radius: 10px;
}
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
    background: %COR%; filter: brightness(1.12); color: #0D0D0D;
}
button[kind="secondary"], button[data-testid="stBaseButton-secondary"] {
    background: transparent; border: 1px solid %BORDA%; color: #F5F5F5; border-radius: 10px;
}
textarea, input { background: %BG% !important; color: #F5F5F5 !important; border-radius: 10px !important; }
div[data-baseweb="textarea"], div[data-baseweb="input"], div[data-baseweb="select"] > div {
    background: %BG% !important; border-color: %BORDA% !important; border-radius: 10px !important;
}
.topbar { display: none; }
@media (max-width: 768px) {
.block-container { padding: 4.6rem 0.9rem 3rem 0.9rem; max-width: 100%; }
header[data-testid="stHeader"] { background: %CARD%; border-bottom: 1px solid %BORDA%; height: 3.2rem; }
data-testid="stDecoration"], [data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"] { display: none !important; }
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapseButton"] { display: flex !important; visibility: visible !important; z-index: 999992; }
header[data-testid="stHeader"] button { color: %COR%; }
.topbar { display: flex; align-items: center; justify-content: flex-end; position: fixed; top: 0; left: 0; right: 0; height: 3.2rem; padding: 0 1rem; z-index: 999991; pointer-events: none; }
.topbar-titulo { position: absolute; left: 0; right: 0; text-align: center; font-weight: 600; font-size: 1rem; color: #F5F5F5; }
.topbar-dir { position: relative; color: #F5F5F5; font-weight: 600; font-size: 0.9rem; white-space: nowrap; }
.topbar-dir span { color: %COR%; }
.topo { padding: 0.7rem 0.9rem; margin-bottom: 0.8rem; }
.topo .nivel, .topo .streak { display: none; }
.card, [class*="st-key-card_"] { border-radius: 12px; padding: 0.9rem 1rem; margin-bottom: 0.8rem; }
[class*="st-key-card_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.4rem; }
[class*="st-key-card_"] [data-testid="stColumn"] { min-width: 0 !important; }
button { min-height: 2.6rem; }
[class*="st-key-chk_"] button, [class*="st-key-ok_"] button { width: 32px; height: 32px; min-height: 32px; }
.xp-tag { font-size: 0.7rem; padding: 2px 8px; }
section[data-testid="stSidebar"] { width: 78vw !important; min-width: 78vw !important; }
}
button[kind="primary"], button[data-testid="stBaseButton-primary"] { background: %COR% !important; color: #F5F5F5 !important; border: none !important; font-weight: 600; white-space: nowrap; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color: #F5F5F5 !important; white-space: nowrap; }
.xp-tag { background: #161616; border: 1px solid %BORDA%; color: #F5A25E; border-radius: 999px; padding: 2px 10px; font-size: 0.75rem; font-weight: 600; white-space: nowrap; }
[class*="st-key-chk_"] button { border: 2px solid #404040 !important; background: transparent !important; }
[class*="st-key-chk_"] button:hover { border-color: %COR% !important; }
.prazo { color: #A0A0A0; font-size: 0.78rem; white-space: nowrap; }
.prazo-urgente { color: #F5A25E; font-size: 0.78rem; white-space: nowrap; }
.tb-menu { width: 2.5rem; flex: none; }
.topbar-titulo { flex: 1; text-align: center; font-weight: 600; font-size: 1rem; color: #F5F5F5; }
.topbar-dir { flex: none; color: #F5F5F5; font-weight: 600; font-size: 0.9rem; white-space: nowrap; }
.topbar-dir span { color: %COR%; }
@media (max-width: 768px) {
.topbar { display: flex !important; justify-content: space-between; align-items: center; gap: 12px; position: fixed; top: 0; left: 0; right: 0; height: 3.2rem; padding: 0 1rem 0 0.6rem; z-index: 999991; pointer-events: none; }
.topbar-titulo { position: static !important; }
.topbar-dir { position: static !important; }
}
.titulo-nivel { font-size: 0.7rem; color: #A0A0A0; font-weight: 400; letter-spacing: 0.04em; }
.dica-premios { color: #A0A0A0; font-size: 0.75rem; margin-top: 0.7rem; }
[class*="st-key-card_topo"] { position: relative; }
.st-key-abrir_premios { position: absolute !important; inset: 0; z-index: 5; margin: 0 !important; }
.st-key-abrir_premios, .st-key-abrir_premios > div, .st-key-abrir_premios button { width: 100% !important; height: 100% !important; }
.st-key-abrir_premios button { opacity: 0; cursor: pointer; }
.m-card { background: %CARD%; border: 1px solid %BORDA%; border-radius: 12px; padding: 14px 16px; margin-bottom: 10px; }
.m-linha { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.m-nivel { font-size: 1.5rem; font-weight: 700; color: #F5F5F5; }
.m-pilula { border: 1px solid %BORDA%; color: #A0A0A0; border-radius: 999px; padding: 2px 10px; font-size: 0.75rem; }
.m-pilula-cor { border: 1px solid %COR%; color: %COR%; border-radius: 999px; padding: 2px 10px; font-size: 0.72rem; white-space: nowrap; }
.m-trilho { height: 8px; background: %BG%; border: 1px solid %BORDA%; border-radius: 999px; overflow: hidden; margin: 12px 0 8px 0; }
.m-preenche { height: 100%; background: %COR%; border-radius: 999px; }
.m-leg { color: #A0A0A0; font-size: 0.78rem; }
.m-titulo { color: #F5F5F5; font-weight: 600; font-size: 0.95rem; display: flex; align-items: center; gap: 8px; }
.m-contador { color: %COR%; font-weight: 700; font-size: 0.95rem; }
.m-slots { display: flex; gap: 8px; margin: 12px 0; }
.m-sec { color: #A0A0A0; font-size: 0.72rem; letter-spacing: 0.14em; text-transform: uppercase; margin: 16px 0 8px 0; }
.m-prox { display: grid; grid-template-columns: 52px 1fr auto; align-items: center; gap: 10px; background: %CARD%; border: 1px solid %BORDA%; border-radius: 10px; padding: 10px 12px; margin-bottom: 6px; }
.m-badge { font-weight: 700; color: #F5F5F5; font-size: 0.9rem; }
.m-premio { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; color: #F5F5F5; font-size: 0.85rem; }
.m-falta { color: #A0A0A0; font-size: 0.75rem; text-align: right; white-space: nowrap; }
.ev-titulo { color: #F5F5F5; font-size: 1.8rem; font-weight: 700; margin: 0 0 1rem 0; }
[class*="st-key-seg_"] [data-testid="stButtonGroup"], [class*="st-key-seg_"] div[role="group"] { gap: 6px; flex-wrap: wrap; }
[class*="st-key-seg_"] button { background: %CARD% !important; border: 1px solid %BORDA% !important; color: #A0A0A0 !important; border-radius: 999px !important; padding: 4px 16px !important; min-height: 2.2rem !important; }
[class*="st-key-seg_"] button[aria-checked="true"], [class*="st-key-seg_"] button[kind="segmented_controlActive"], [class*="st-key-seg_"] button[data-testid="stBaseButton-segmented_controlActive"] { border: 1px solid %COR% !important; color: %COR% !important; background: %CARD% !important; }
.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 14px 0; }
.kpi { background: %CARD%; border: 1px solid %BORDA%; border-radius: 10px; padding: 14px; min-width: 0; }
.kpi-rot { color: #A0A0A0; font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase; }
.kpi-val { color: #F5F5F5; font-size: 1.5rem; font-weight: 700; margin-top: 4px; white-space: nowrap; }
.kpi-delta { color: %COR%; font-size: 0.72rem; margin-top: 2px; }
@media (max-width: 768px) {
.kpi-grid { grid-template-columns: repeat(2, 1fr); }
.kpi-val { font-size: 1.3rem; }
}
.pg-titulo { color: #F5F5F5; font-size: 1.8rem; font-weight: 700; margin: 0; }
.pg-sub { color: #A0A0A0; font-size: 0.9rem; margin: 2px 0 1rem 0; }
.st-key-card_nova_rotina [data-testid="stWidgetLabel"] p, .st-key-card_nova_rotina label p { color: #B0B0B0 !important; font-size: 0.85rem !important; }
.st-key-card_nova_rotina [data-testid="stForm"] { border: none !important; padding: 0 !important; }
.st-key-dias_nova [data-testid="stButtonGroup"], [class*="st-key-dias_"] [data-testid="stButtonGroup"] { display: flex; flex-wrap: nowrap; gap: 6px; width: 100%; }
[class*="st-key-dias_"] button { flex: 1; min-width: 0 !important; padding: 0 2px !important; min-height: 2.5rem !important; font-size: 0.78rem !important; background: %BG% !important; border: 1px solid %BORDA% !important; color: #A0A0A0 !important; border-radius: 10px !important; }
[class*="st-key-dias_"] button[kind="pillsActive"], [class*="st-key-dias_"] button[data-testid="stBaseButton-pillsActive"] { background: %COR% !important; border-color: %COR% !important; color: #F5F5F5 !important; }
.rot-nome { color: #F5F5F5; font-weight: 700; font-size: 1rem; }
.rot-dias { color: #A0A0A0; font-size: 0.78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rot-pausada { opacity: 0.45; }
.xp-pilula { border: 1px solid %COR%; color: #F5A25E; border-radius: 999px; padding: 2px 9px; font-size: 0.72rem; font-weight: 600; white-space: nowrap; }
[class*="st-key-ic_"] button { background: transparent !important; border: none !important; color: #A0A0A0 !important; min-height: 2rem !important; padding: 0 !important; }
[class*="st-key-ic_"] button:hover { color: %COR% !important; }
[class*="st-key-card_r_"] [data-testid="stToggle"] { justify-content: center; }
.hist-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px; margin: 6px 0 16px 0; }
.hist-kpi { background: %CARD%; border: 1px solid %BORDA%; border-radius: 10px; padding: 12px; min-width: 0; }
.hist-kpi .kpi-rot { white-space: normal; letter-spacing: 0.06em; }
.hist-kpi .kpi-val { font-size: 1.4rem; }
[class*="st-key-seg_hist"] button { background: %CARD% !important; border: 1px solid %BORDA% !important; color: #A0A0A0 !important; border-radius: 999px !important; padding: 4px 16px !important; min-height: 2.2rem !important; }
[class*="st-key-seg_hist"] button[aria-checked="true"], [class*="st-key-seg_hist"] button[kind="segmented_controlActive"], [class*="st-key-seg_hist"] button[data-testid="stBaseButton-segmented_controlActive"] { border: 1px solid %COR% !important; color: %COR% !important; }
.st-key-busca_hist input:focus { border-color: %COR% !important; box-shadow: none !important; }
.st-key-busca_hist div[data-baseweb="input"]:focus-within { border-color: %COR% !important; }
.h-linha { display: flex; align-items: center; gap: 10px; min-width: 0; }
.h-ic { flex: none; display: flex; }
.h-nome { color: #F5F5F5; font-weight: 700; font-size: 0.95rem; overflow-wrap: anywhere; }
.h-data { color: #A0A0A0; font-size: 0.75rem; }
.xp-pilula-off { border: 1px solid %BORDA%; color: #A0A0A0; border-radius: 999px; padding: 2px 9px; font-size: 0.72rem; font-weight: 600; white-space: nowrap; }
[class*="st-key-hist_ic_"] button { background: transparent !important; border: 1px solid %BORDA% !important; color: #A0A0A0 !important; min-height: 2.2rem !important; min-width: 2.2rem !important; padding: 0 !important; border-radius: 10px !important; }
[class*="st-key-hist_ic_"] button:hover { color: %COR% !important; border-color: %COR% !important; }
button[data-testid="stBaseButton-primaryFormSubmit"] { background: %COR% !important; color: #F5F5F5 !important; border: none !important; border-radius: 10px !important; font-weight: 700 !important; }
button[data-testid="stBaseButton-primaryFormSubmit"] p { color: #F5F5F5 !important; font-weight: 700 !important; }
button[data-testid="stBaseButton-primaryFormSubmit"]:hover { filter: brightness(1.1); }
.st-key-card_nova_nota [data-testid="stForm"] { border: none !important; padding: 0 !important; }
.linha-div { border-top: 1px solid %BORDA%; margin: 18px 0 14px 0; }
.sub-notas { color: #A0A0A0; font-size: 0.8rem; letter-spacing: 0.08em; text-transform: uppercase; }
.st-key-busca_notas input:focus { border-color: %COR% !important; box-shadow: none !important; }
[class*="st-key-card_n_"] { padding: 14px !important; margin-bottom: 10px !important; border-radius: 12px !important; }
[class*="st-key-card_n_"] [data-testid="stVerticalBlock"] { gap: 0.4rem; }
.n-data { color: #808080; font-size: 0.78rem; }
.n-texto { color: #F5F5F5; font-size: 0.95rem; line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere; margin: 0; }
[class*="st-key-nic_"] button { background: transparent !important; border: none !important; color: #808080 !important; min-height: 1.8rem !important; height: 1.8rem; padding: 0 !important; }
[class*="st-key-nic_"] button:hover { color: %COR% !important; }
[class*="st-key-seg_cornota"] button { background: %BG% !important; border: 1px solid %BORDA% !important; color: #A0A0A0 !important; border-radius: 999px !important; padding: 2px 12px !important; min-height: 2rem !important; font-size: 0.78rem !important; }
[class*="st-key-seg_cornota"] button[kind="pillsActive"], [class*="st-key-seg_cornota"] button[data-testid="stBaseButton-pillsActive"] { border-color: %COR% !important; color: %COR% !important; }
[data-stale="true"] { opacity: 1 !important; transition: none !important; }
</style>
"""
CSS = (
    CSS.replace("%BG%", tema["bg"]).replace("%CARD%", tema["card"])
    .replace("%BORDA%", tema["borda"]).replace("%COR_SUAVE%", hex_rgba(cor, 0.15))
    .replace("%COR%", cor)
)
st.markdown(CSS, unsafe_allow_html=True)

# ---------------- ÍCONES SVG ----------------
def icone(nome, cor_icone="#A0A0A0", tam=16):
    caminhos = {
        "relogio": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
        "desfazer": '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
        "escudo": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/>',
        "chama": '<path d="M12 3c1 4 5 5.5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-5 1-9z"/>',
        "medalha": '<circle cx="12" cy="9" r="5"/><path d="M9 13.5L7.5 21 12 18.5 16.5 21 15 13.5"/>',
        "cadeado": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
        "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    }
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{cor_icone}" stroke-width="1.6" stroke-linecap="round" '
            f'stroke-linejoin="round" style="vertical-align:middle">{caminhos[nome]}</svg>')


def slot_escudo(cheio):
    """Slot retangular: preenchido na cor de destaque ou só com contorno."""
    if cheio:
        fundo, borda, traco = cor, cor, "#0D0D0D"
    else:
        fundo, borda, traco = "transparent", tema["borda"], "#404040"
    return (f'<div style="flex:1;height:46px;border-radius:10px;background:{fundo};'
            f'border:1px solid {borda};display:flex;align-items:center;'
            f'justify-content:center">{icone("escudo", traco, 22)}</div>')

# ---------------- FUNÇÕES AUXILIARES ----------------
def xp_da_tarefa(esforco):
    chave = {"fácil": "xp_facil", "médio": "xp_medio", "difícil": "xp_dificil"}[esforco]
    return int(cfg[chave])


def concluir(tarefa_id, esforco):
    """Roda quando você clica no quadradinho."""
    db.concluir_tarefa(tarefa_id, hoje)
    st.session_state["msg"] = f"+{xp_da_tarefa(esforco)} XP! Bom trabalho 🔥"


def objetivo_padrao():
    """Metas rápidas ficam num objetivo 'Metas do dia' (criado sozinho)."""
    db.adicionar_area("Geral", "📌")
    area = next(a for a in db.listar_areas() if a["nome"] == "Geral")

    def achar():
        return next(
            (o for o in db.listar_objetivos()
             if o["area_id"] == area["id"] and o["titulo"] == "Metas do dia"),
            None,
        )

    if not achar():
        db.adicionar_objetivo(area["id"], "Metas do dia", "", "")
    return achar()["id"]


@st.dialog("Nova meta")
def dialogo_nova_meta():
    titulo = st.text_input("O que você quer cumprir?")
    esforco = st.selectbox(
        "Esforço", ["fácil", "médio", "difícil"], index=1,
        format_func=lambda e: f"{e} (+{xp_da_tarefa(e)} XP)",
    )
    com_prazo = st.checkbox("Definir prazo", value=True)
    prazo = st.date_input(
        "Prazo final", value=hoje_d, min_value=hoje_d,
        disabled=not com_prazo, format="DD/MM/YYYY",
    )
    if com_prazo:
        st.caption(
            f"Se não concluir até {prazo.strftime('%d/%m/%Y')}, "
            f"você perde {xp_da_tarefa(esforco)} XP."
        )
    else:
        st.caption("Sem prazo: a meta fica na lista até você concluir.")

    if st.button("Adicionar", type="primary") and titulo.strip():
        db.adicionar_tarefa(
            objetivo_padrao(), titulo.strip(), esforco, "média",
            str(prazo) if com_prazo else None,
        )
        st.rerun()

if "msg" in st.session_state:
    st.toast(st.session_state.pop("msg"))


# ---------------- ESTATÍSTICAS ----------------
# Rotinas: cria a meta de hoje para cada rotina que vale hoje
for r in db.recorrentes_para_gerar(hoje, hoje_d.weekday()):
    db.adicionar_tarefa(objetivo_padrao(), r["titulo"], r["esforco"], "média", hoje)
    db.marcar_gerada(r["id"], hoje)

# ---------------- ESTATÍSTICAS, DESCANSOS E NÍVEL ----------------
minimo = int(cfg["minimo_streak"])
maximo_desc = int(cfg["descanso_max"])

# Na primeira vez, registra a data de início das penalidades
if "penalidade_desde" not in cfg:
    db.salvar_config("penalidade_desde", hoje)
    cfg["penalidade_desde"] = hoje

todas = db.listar_tarefas()
contagem_por_dia = {}
for t in todas:
    if t["status"] == "concluída" and t["data_conclusao"]:
        d = t["data_conclusao"]
        contagem_por_dia[d] = contagem_por_dia.get(d, 0) + 1

# Dias de descanso: protegem os dias que já terminaram
primeira_vez = "descansos" not in cfg
estoque = 1 if primeira_vez else int(cfg["descansos"])
protegidos = {d for d in cfg.get("dias_protegidos", "").split(",") if d}
ultimo_check = (date.fromisoformat(cfg["descanso_check"])
                if cfg.get("descanso_check") else None)
datas_com_prazo = {t["data_prevista"] for t in todas
                   if t["status"] == "pendente" and t["data_prevista"]
                   and t["data_prevista"] < hoje}

estoque, protegidos, novos, novo_check = gam.processar_descansos(
    hoje_d, ultimo_check, estoque, protegidos, contagem_por_dia,
    datas_com_prazo, minimo,
)
for d in sorted(novos):
    st.toast(f"🛡️ Um dia de descanso protegeu você em "
             f"{date.fromisoformat(d).strftime('%d/%m')}")
if primeira_vez or novos or novo_check.isoformat() != cfg.get("descanso_check"):
    db.salvar_config("descansos", estoque)
    db.salvar_config("dias_protegidos", ",".join(sorted(protegidos)[-365:]))
    db.salvar_config("descanso_check", novo_check.isoformat())

# Metas vencidas expiram (as dos dias protegidos não custam XP)
expiradas = db.expirar_tarefas(
    hoje,
    {e: xp_da_tarefa(e) for e in ["fácil", "médio", "difícil"]},
    cfg["penalidade_desde"],
    protegidos,
)
if expiradas:
    perdido = sum(x["xp"] for x in expiradas)
    st.toast(f"⏰ {len(expiradas)} meta(s) expirou(aram): −{perdido} XP")

todas = db.listar_tarefas()
concluidas = [t for t in todas if t["status"] == "concluída"]
xp_total = max(0, sum(xp_da_tarefa(t["esforco"]) for t in concluidas)
               - db.total_xp_perdido())

# Dias protegidos contam como dias cumpridos para a ofensiva
contagem_streak = dict(contagem_por_dia)
for d in protegidos:
    contagem_streak[d] = max(contagem_streak.get(d, 0), minimo)
streak_atual, _ = gam.calcular_streaks(contagem_streak, minimo, hoje_d)

nivel, xp_no_nivel, xp_necessario = gam.calcular_nivel(
    xp_total, cfg["xp_base_nivel"], cfg["xp_incremento"]
)
titulo_nivel = gam.titulo_do_nivel(nivel, cfg["titulos_marcos"])

# Prêmio por nível máximo inédito
maior = int(cfg.get("maior_nivel", nivel))
if nivel > maior:
    ganho = gam.descansos_por_subida(maior, nivel)
    novo_estoque = min(maximo_desc, estoque + ganho)
    st.balloons()
    if novo_estoque > estoque:
        st.toast(f"🎊 Nível {nivel}! +{novo_estoque - estoque} dia(s) de descanso 🛡️")
    else:
        st.toast(f"🎊 Nível {nivel}! Seu estoque de descansos já está cheio.")
    if gam.titulo_do_nivel(nivel, cfg["titulos_marcos"]) != gam.titulo_do_nivel(
            maior, cfg["titulos_marcos"]):
        st.toast(f"🏅 Novo título: {titulo_nivel}")
    estoque = novo_estoque
    db.salvar_config("descansos", estoque)
    db.salvar_config("maior_nivel", nivel)
elif "maior_nivel" not in cfg:
    db.salvar_config("maior_nivel", nivel)

# ---------------- BARRA LATERAL ----------------
if "pagina" not in st.session_state:
    st.session_state["pagina"] = "inicio"
pagina = st.session_state["pagina"]


def ir_para(destino):
    st.session_state["pagina"] = destino
    st.session_state["fechar_menu"] = True

nome = cfg["nome_usuario"]
with st.sidebar:
    st.markdown(
        f"""<div class="avatar">{nome[:1].upper()}</div><div class="handle">@{nome.upper()}<br><span class="titulo-nivel">🏅 {titulo_nivel}</span></div>""",
        unsafe_allow_html=True,
    )
    for pid, rotulo in [("inicio", "🏠  Início"), ("evolucao", "📈  Evolução"),
                        ("historico", "📜  Histórico"), ("rotinas", "🔁  Rotina"),
                        ("notas", "📝  Anotações")]:
        st.button(rotulo, key=f"nav_{pid}", on_click=ir_para,
                  args=(pid,), width="stretch")

    st.markdown(
        f"""<style>.st-key-nav_{pagina} button {{ background: {tema['bg']} !important; border: 1px solid {tema['borda']} !important; border-left: 3px solid {cor} !important; color: #F5F5F5 !important; }}</style>""",
        unsafe_allow_html=True,
    )
    st.markdown('<div style="height:30vh"></div>', unsafe_allow_html=True)

    with st.popover("🎨 Configurações"):
        nova_cor = st.color_picker("Cor de destaque", cor)
        novo_tema = st.selectbox(
            "Tema", list(TEMAS), index=list(TEMAS).index(cfg["tema"])
            if cfg["tema"] in TEMAS else 0,
        )
        novo_nome = st.text_input("Seu nome", nome)
        novo_max = st.number_input("Máx. de dias de descanso", 1, 10, maximo_desc)
        novos_titulos = st.text_input(
            "Títulos (nível:nome, separados por vírgula)", cfg["titulos_marcos"]
        )
        if st.button("Salvar", type="primary", key="salva_cfg"):
            db.salvar_config("cor_destaque", nova_cor)
            db.salvar_config("tema", novo_tema)
            db.salvar_config("nome_usuario", novo_nome.strip() or "Você")
            db.salvar_config("descanso_max", novo_max)
            db.salvar_config("titulos_marcos", novos_titulos.strip() or gam.TITULOS_PADRAO)
            st.rerun()

    if st.button("Sair", width="stretch"):
        _tk = st.session_state.get("_token_atual") or st.context.cookies.get(COOKIE)
        if _tk:
            db.apagar_sessao(auth.hash_token(_tk))
        st.session_state.clear()
        st.session_state["_limpar_cookie"] = True
        st.rerun()

# ---------------- CABEÇALHO MOBILE ----------------
TITULOS_PAGINA = {"inicio": "Início", "evolucao": "Evolução", "historico": "Histórico",
                  "rotinas": "Rotina", "notas": "Anotações"}
st.markdown(
    f"""<style>
@media (max-width: 768px) {{
header[data-testid="stHeader"] {{ display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important; padding: 0 12px !important; height: 3.2rem !important; background: {tema['card']} !important; border-bottom: 1px solid {tema['borda']} !important; }}
header[data-testid="stHeader"]::before {{ content: "{TITULOS_PAGINA.get(pagina, 'Início')}"; order: 2; flex: 1; text-align: center; font-weight: 600; font-size: 1rem; color: #F5F5F5; position: static !important; line-height: 1; }}
header[data-testid="stHeader"]::after {{ content: "Nív {nivel} · {streak_atual}"; order: 3; flex: none; border: 1px solid {cor}; color: {cor}; border-radius: 999px; padding: 4px 10px; font-weight: 600; font-size: 0.8rem; white-space: nowrap; position: static !important; line-height: 1; }}
header[data-testid="stHeader"] > * {{ order: 1; flex: none; }}
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stToolbarActions"], [data-testid="stDecoration"] {{ display: none !important; }}
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"], [data-testid="stToolbar"] {{ display: flex !important; visibility: visible !important; opacity: 1 !important; position: static !important; order: 1 !important; flex: none !important; color: {cor} !important; z-index: 999992; }}
.block-container {{ padding-top: 4.2rem !important; }}
}}
</style>""",
    unsafe_allow_html=True,
)

# ---------------- PÁGINA: ANOTAÇÕES ----------------
if pagina == "notas":
    import html as _html

    CORES_NOTA = {"Destaque": None, "Cinza": "#8A8F98", "Azul": "#5B8DEF",
                  "Verde": "#4CAF8E", "Roxo": "#9B7EDE", "Dourado": "#C9A227"}
    nome_da_cor = {v: k for k, v in CORES_NOTA.items()}

    st.markdown('<div class="pg-titulo">Anotações</div>', unsafe_allow_html=True)

    with st.container(key="card_nova_nota"):
        with st.form("form_nota", clear_on_submit=True, border=False):
            texto_novo = st.text_area(
                "Nova nota", height=100, label_visibility="collapsed",
                placeholder="Escreva sua nota aqui...",
            )
            f1, f2 = st.columns([3, 1.3], vertical_alignment="center")
            with f1.container(key="seg_cornota_nova"):
                cor_escolhida = st.pills("Cor", list(CORES_NOTA), default="Destaque",
                                         key="pills_cor_nova",
                                         label_visibility="collapsed") or "Destaque"
            enviar = f2.form_submit_button("Criar Nota", type="primary", width="stretch")
            if enviar and texto_novo.strip():
                db.adicionar_anotacao(hoje, texto_novo.strip(), None,
                                      CORES_NOTA[cor_escolhida])
                st.session_state["msg"] = "Nota criada"
                st.rerun()

    st.markdown('<div class="linha-div"></div>', unsafe_allow_html=True)

    h1, h2 = st.columns([1.2, 1], vertical_alignment="center")
    with h2.container(key="busca_notas"):
        busca = st.text_input("Buscar", placeholder="Buscar...",
                              label_visibility="collapsed")
    notas = db.listar_anotacoes(busca.strip())
    h1.markdown(f'<div class="sub-notas">Notas salvas ({len(notas)})</div>',
                unsafe_allow_html=True)

    # Borda lateral de cada nota (cor própria ou a cor de destaque)
    css_notas = "".join(
        f'.st-key-card_n_{n["id"]} {{ border-left: 3px solid {n.get("cor") or cor} !important; }}'
        for n in notas
    )
    if css_notas:
        st.markdown(f"<style>{css_notas}</style>", unsafe_allow_html=True)

    if not notas:
        st.markdown('<div class="m-leg" style="margin-top:1rem">Nenhuma nota encontrada.</div>',
                    unsafe_allow_html=True)

    for n in notas:
        try:
            data_bonita = date.fromisoformat(n["data"]).strftime("%d/%m/%Y")
        except ValueError:
            data_bonita = n["data"]

        with st.container(key=f"card_n_{n['id']}"):
            c1, c2, c3 = st.columns([6, 0.8, 0.8], vertical_alignment="center")
            c1.markdown(f'<span class="n-data">{data_bonita}</span>', unsafe_allow_html=True)

            with c2.container(key=f"nic_ed_{n['id']}"):
                with st.popover("\u200b", icon=":material/edit:"):
                    editado = st.text_area("Editar", n["texto"], key=f"ed_{n['id']}",
                                           label_visibility="collapsed")
                    with st.container(key=f"seg_cornota_{n['id']}"):
                        cor_atual = nome_da_cor.get(n.get("cor"), "Destaque")
                        nova_cor_n = st.pills("Cor", list(CORES_NOTA), default=cor_atual,
                                              key=f"pc_{n['id']}",
                                              label_visibility="collapsed") or "Destaque"
                    if st.button("Salvar", key=f"se_{n['id']}", type="primary",
                                 width="stretch") and editado.strip():
                        db.atualizar_anotacao(n["id"], editado.strip(), n["area_id"],
                                              CORES_NOTA[nova_cor_n])
                        st.rerun()

            with c3.container(key=f"nic_rm_{n['id']}"):
                if st.button("\u200b", icon=":material/delete:", key=f"ap_{n['id']}",
                             help="Excluir"):
                    db.apagar_anotacao(n["id"])
                    st.rerun()

            st.markdown(f'<p class="n-texto">{_html.escape(n["texto"])}</p>',
                        unsafe_allow_html=True)

    st.stop()

# ---------------- PÁGINA: ROTINAS ----------------
if pagina == "rotinas":
    st.markdown('<div class="pg-titulo">Rotinas</div>'
                '<div class="pg-sub">Metas que se criam sozinhas nos dias escolhidos.</div>',
                unsafe_allow_html=True)

    def dias_para_texto(selecionados):
        return ",".join(str(DIAS_SEMANA.index(d)) for d in selecionados)

    with st.container(key="card_nova_rotina"):
        st.markdown('<div class="titulo-card">Nova rotina</div>', unsafe_allow_html=True)
        with st.form("form_rotina", clear_on_submit=True, border=False):
            titulo_r = st.text_input("Nome da rotina", placeholder="Ex.: Academia")
            esforco_r = st.selectbox(
                "Esforço", ["fácil", "médio", "difícil"], index=1,
                format_func=lambda e: f"{e} (+{xp_da_tarefa(e)} XP)",
            )
            st.markdown('<div style="color:#B0B0B0;font-size:0.85rem;margin-bottom:4px">'
                        'Dias da semana</div>', unsafe_allow_html=True)
            with st.container(key="dias_nova"):
                dias_r = st.pills("Dias", DIAS_SEMANA, selection_mode="multi",
                                  default=DIAS_SEMANA, key="pills_nova",
                                  label_visibility="collapsed")
            if st.form_submit_button("Criar rotina", type="primary", width="stretch"):
                if titulo_r.strip() and dias_r:
                    db.adicionar_recorrente(titulo_r.strip(), esforco_r,
                                            dias_para_texto(dias_r))
                    st.session_state["msg"] = "Rotina criada"
                    st.rerun()
                else:
                    st.warning("Escreva um nome e escolha pelo menos um dia.")

    rotinas = db.listar_recorrentes()
    if not rotinas:
        st.markdown('<div class="m-leg" style="margin-top:1rem">Nenhuma rotina ainda.</div>',
                    unsafe_allow_html=True)

    for r in rotinas:
        idx = [int(x) for x in r["dias"].split(",") if x != ""]
        ativa = bool(r["ativa"])
        classe = "" if ativa else "rot-pausada"
        with st.container(key=f"card_r_{r['id']}"):
            c1, c2, c3, c4, c5 = st.columns([3.2, 1.3, 1, 0.8, 0.8],
                                            vertical_alignment="center")
            c1.markdown(
                f'<div class="{classe}"><div class="rot-nome">{r["titulo"]}</div>'
                f'<div class="rot-dias">{" · ".join(DIAS_SEMANA[i] for i in sorted(idx))}'
                f'{"" if ativa else " · pausada"}</div></div>',
                unsafe_allow_html=True,
            )
            c2.markdown(f'<span class="xp-pilula">+{xp_da_tarefa(r["esforco"])} XP</span>',
                        unsafe_allow_html=True)
            c3.toggle("Ativa", value=ativa, key=f"tg_{r['id']}",
                      label_visibility="collapsed",
                      on_change=db.alternar_recorrente, args=(r["id"],))
            with c4.container(key=f"ic_ed_{r['id']}"):
                with st.popover("\u200b", icon=":material/edit:"):
                    novo_t = st.text_input("Nome", r["titulo"], key=f"rt_{r['id']}")
                    lista_esf = ["fácil", "médio", "difícil"]
                    novo_e = st.selectbox("Esforço", lista_esf,
                                          index=lista_esf.index(r["esforco"]),
                                          key=f"re_{r['id']}")
                    with st.container(key=f"dias_ed_{r['id']}"):
                        novos_d = st.pills("Dias", DIAS_SEMANA, selection_mode="multi",
                                           default=[DIAS_SEMANA[i] for i in idx],
                                           key=f"rd_{r['id']}",
                                           label_visibility="collapsed")
                    if st.button("Salvar", key=f"rs_{r['id']}", type="primary",
                                 width="stretch") and novos_d:
                        db.atualizar_recorrente(r["id"], novo_t.strip() or r["titulo"],
                                                novo_e, dias_para_texto(novos_d))
                        st.rerun()
            with c5.container(key=f"ic_rm_{r['id']}"):
                if st.button("\u200b", icon=":material/delete:", key=f"rx_{r['id']}",
                             help="Excluir rotina"):
                    db.apagar_recorrente(r["id"])
                    st.rerun()

    st.stop()
    
# ---------------- PÁGINA: EVOLUÇÃO ----------------
if pagina == "evolucao":
    import calendar

    MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
             "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]

    st.markdown('<div class="ev-titulo">Evolução</div>', unsafe_allow_html=True)

    with st.container(key="seg_periodo"):
        modo = st.segmented_control("Período", ["Mensal", "Anual"], default="Mensal",
                                    key="ev_modo", label_visibility="collapsed") or "Mensal"
    with st.container(key="seg_metrica"):
        metrica = st.segmented_control("Métrica", ["Tarefas concluídas", "XP ganho"],
                                       default="Tarefas concluídas", key="ev_metrica",
                                       label_visibility="collapsed") or "Tarefas concluídas"
    unidade = "tarefa(s)" if metrica == "Tarefas concluídas" else "XP"

    por_dia = {}
    for t in concluidas:
        d = t["data_conclusao"]
        if d:
            v = 1 if metrica == "Tarefas concluídas" else xp_da_tarefa(t["esforco"])
            por_dia[d] = por_dia.get(d, 0) + v

    anos = sorted({int(d[:4]) for d in por_dia if d[:4].isdigit()} | {hoje_d.year},
                  reverse=True)

    def total_mes(ano, mes):
        return sum(v for d, v in por_dia.items() if d.startswith(f"{ano}-{mes:02d}-"))

    def total_ano(ano):
        return sum(v for d, v in por_dia.items() if d.startswith(f"{ano}-"))

    def delta_texto(atual, anterior):
        if anterior == 0:
            return ""
        return f'<div class="kpi-delta">{(atual - anterior) / anterior * 100:+.0f}% vs. anterior</div>'

    def kpis(itens):
        html = "".join(
            f'<div class="kpi"><div class="kpi-rot">{r}</div>'
            f'<div class="kpi-val">{v}</div>{extra}</div>'
            for r, v, extra in itens
        )
        st.markdown(f'<div class="kpi-grid">{html}</div>', unsafe_allow_html=True)

    def estilizar(fig, grade_y=True):
        fig.update_layout(
            height=300, margin=dict(l=0, r=0, t=10, b=0),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False, font=dict(color="#A0A0A0"),
            hoverlabel=dict(bgcolor="#161616", bordercolor="#262626",
                            font=dict(color="#F5F5F5")),
            xaxis=dict(showgrid=False, showline=False, zeroline=False, fixedrange=True),
            yaxis=dict(showgrid=grade_y, gridcolor="rgba(255,255,255,0.05)",
                       zeroline=False, showline=False, fixedrange=True,
                       rangemode="tozero", tickformat="d"),
        )
        return fig

    if modo == "Mensal":
        s1, s2 = st.columns(2)
        ano = s1.selectbox("Ano", anos, key="ev_ano_m")
        mes_padrao = hoje_d.month - 1 if ano == hoje_d.year else 0
        mes_nome = s2.selectbox("Mês", MESES, index=mes_padrao, key="ev_mes")
        mes = MESES.index(mes_nome) + 1

        n_dias = calendar.monthrange(ano, mes)[1]
        eixo_x = list(range(1, n_dias + 1))
        eixo_y = [por_dia.get(f"{ano}-{mes:02d}-{d:02d}", 0) for d in eixo_x]

        total = sum(eixo_y)
        dias_ativos = len([v for v in eixo_y if v > 0])
        melhor = max(eixo_y)
        dia_melhor = eixo_x[eixo_y.index(melhor)] if melhor > 0 else None
        ano_ant, mes_ant = (ano - 1, 12) if mes == 1 else (ano, mes - 1)

        kpis([
            (f"Total ({unidade})", total, delta_texto(total, total_mes(ano_ant, mes_ant))),
            ("Dias ativos", f"{dias_ativos}/{n_dias}", ""),
            ("Melhor dia", f"dia {dia_melhor}" if dia_melhor else "—", ""),
            ("Média/dia ativo", f"{total / dias_ativos:.1f}" if dias_ativos else "0", ""),
        ])

        com_ativ = [(x, y) for x, y in zip(eixo_x, eixo_y) if y > 0]
        prot_dias = [d for d in eixo_x
                     if f"{ano}-{mes:02d}-{d:02d}" in protegidos]

        with st.container(key="card_ev_mensal"):
            st.markdown(f'<div class="titulo-card">{mes_nome} de {ano} · por dia</div>',
                        unsafe_allow_html=True)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=eixo_x, y=eixo_y, mode="lines", line_shape="spline",
                line=dict(color=cor, width=3, smoothing=0.6),
                fill="tozeroy", fillcolor=hex_rgba(cor, 0.18),
                hovertemplate="Dia %{x}: %{y} " + unidade + "<extra></extra>",
            ))
            if com_ativ:
                fig.add_trace(go.Scatter(
                    x=[p[0] for p in com_ativ], y=[p[1] for p in com_ativ],
                    mode="markers", marker=dict(size=7, color=cor,
                                                line=dict(width=2, color="#161616")),
                    hovertemplate="Dia %{x}: %{y} " + unidade + "<extra></extra>",
                ))
            if prot_dias:
                fig.add_trace(go.Scatter(
                    x=prot_dias, y=[0] * len(prot_dias), mode="markers",
                    marker=dict(size=11, symbol="diamond-open", color=cor,
                                line=dict(width=2, color=cor)),
                    hovertemplate="Dia %{x}: dia de descanso<extra></extra>",
                ))
            fig = estilizar(fig)
            fig.update_xaxes(dtick=1 if n_dias <= 16 else 5)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            if prot_dias:
                st.markdown(
                    f'<div class="m-leg">{icone("escudo", cor, 13)} Losango = dia de descanso</div>',
                    unsafe_allow_html=True)
    else:
        ano = st.selectbox("Ano", anos, key="ev_ano_a")
        eixo_x = [m[:3] for m in MESES]
        eixo_y = [total_mes(ano, m) for m in range(1, 13)]

        total = sum(eixo_y)
        meses_ativos = len([v for v in eixo_y if v > 0])
        melhor = max(eixo_y)
        mes_melhor = MESES[eixo_y.index(melhor)][:3] if melhor > 0 else "—"

        kpis([
            (f"Total ({unidade})", total, delta_texto(total, total_ano(ano - 1))),
            ("Meses ativos", f"{meses_ativos}/12", ""),
            ("Melhor mês", mes_melhor, ""),
            ("Média/mês ativo", f"{total / meses_ativos:.1f}" if meses_ativos else "0", ""),
        ])

        with st.container(key="card_ev_anual"):
            st.markdown(f'<div class="titulo-card">{ano} · por mês</div>',
                        unsafe_allow_html=True)
            fig = go.Figure(go.Bar(
                x=eixo_x, y=eixo_y, marker=dict(color=cor),
                hovertemplate="%{x}: %{y} " + unidade + "<extra></extra>",
            ))
            st.plotly_chart(estilizar(fig), width="stretch",
                            config={"displayModeBar": False})

    st.stop()
    
# ---------------- PÁGINA: HISTÓRICO ----------------
if pagina == "historico":
    st.markdown('<div class="pg-titulo">Histórico</div>'
                '<div class="pg-sub">Metas concluídas e expiradas.</div>',
                unsafe_allow_html=True)

    expiradas_lista = [t for t in todas if t["status"] == "expirada"]
    xp_ganho = sum(xp_da_tarefa(t["esforco"]) for t in concluidas)
    xp_perdido_total = db.total_xp_perdido()
    finalizadas = len(concluidas) + len(expiradas_lista)
    taxa = int(100 * len(concluidas) / finalizadas) if finalizadas else 0

    resumo = [("Concluídas", len(concluidas)), ("Expiradas", len(expiradas_lista)),
              ("XP ganho", xp_ganho), ("XP perdido", xp_perdido_total),
              ("Taxa de conclusão", f"{taxa}%")]
    st.markdown(
        '<div class="hist-grid">' + "".join(
            f'<div class="hist-kpi"><div class="kpi-rot">{r}</div>'
            f'<div class="kpi-val">{v}</div></div>' for r, v in resumo
        ) + '</div>',
        unsafe_allow_html=True,
    )

    with st.container(key="seg_hist"):
        filtro_status = st.segmented_control(
            "Mostrar", ["Todas", "Concluídas", "Expiradas"], default="Todas",
            key="hist_filtro", label_visibility="collapsed") or "Todas"
    with st.container(key="busca_hist"):
        busca_h = st.text_input("Buscar", placeholder="Buscar meta...",
                                label_visibility="collapsed")

    itens = []
    if filtro_status in ("Todas", "Concluídas"):
        itens += concluidas
    if filtro_status in ("Todas", "Expiradas"):
        itens += expiradas_lista
    if busca_h.strip():
        itens = [t for t in itens if busca_h.strip().lower() in t["titulo"].lower()]

    def data_do_item(t):
        if t["status"] == "concluída":
            return t["data_conclusao"] or ""
        return t["data_prevista"] or ""

    def formatar(d):
        try:
            return date.fromisoformat(d).strftime("%d/%m/%Y")
        except (ValueError, TypeError):
            return d or "—"

    itens.sort(key=data_do_item, reverse=True)
    LIMITE = 50

    if not itens:
        st.markdown('<div class="m-leg" style="margin-top:1rem">Nada por aqui ainda.</div>',
                    unsafe_allow_html=True)

    for t in itens[:LIMITE]:
        feita = t["status"] == "concluída"
        ic = icone("check", cor, 20) if feita else icone("relogio", "#A0A0A0", 20)
        legenda = (f"concluída em {formatar(t['data_conclusao'])}" if feita
                   else f"prazo era {formatar(t['data_prevista'])}")
        pilula = (f'<span class="xp-pilula">+{xp_da_tarefa(t["esforco"])} XP</span>' if feita
                  else f'<span class="xp-pilula-off">−{t["xp_perdido"] or 0} XP</span>')
        with st.container(key=f"card_h_{t['id']}"):
            c1, c2, c3 = st.columns([5, 1.6, 0.9], vertical_alignment="center")
            c1.markdown(
                f'<div class="h-linha"><div class="h-ic">{ic}</div><div>'
                f'<div class="h-nome">{t["titulo"]}</div>'
                f'<div class="h-data">{legenda}</div></div></div>',
                unsafe_allow_html=True)
            c2.markdown(pilula, unsafe_allow_html=True)
            with c3.container(key=f"hist_ic_{t['id']}"):
                with st.popover("\u200b", icon=":material/undo:"):
                    st.caption("Reabrir esta meta")
                    novo_prazo = st.date_input(
                        "Novo prazo", value=hoje_d, min_value=hoje_d,
                        format="DD/MM/YYYY", key=f"np_{t['id']}")
                    if st.button("Reabrir", key=f"rv_{t['id']}", type="primary",
                                 width="stretch"):
                        db.reativar_tarefa(t["id"], str(novo_prazo))
                        st.session_state["msg"] = "Meta de volta ao Início"
                        st.rerun()

    if len(itens) > LIMITE:
        st.caption(f"Mostrando as {LIMITE} mais recentes de {len(itens)}. "
                   "Use a busca para achar as outras.")

    st.stop()

# ---------------- TOPO: XP, NÍVEL, STREAK ----------------
@st.dialog("Prêmios e níveis")
def dialogo_premios():
    pct_m = int(100 * xp_no_nivel / xp_necessario)

    # Bloco 1: status atual
    st.markdown(
        f"""<div class="m-card"><div class="m-linha"><div style="display:flex;align-items:center;gap:10px"><span class="m-nivel">Nível {nivel}</span><span class="m-pilula">{titulo_nivel}</span></div></div><div class="m-trilho"><div class="m-preenche" style="width:{pct_m}%"></div></div><div class="m-leg">{xp_no_nivel} / {xp_necessario} XP para o Nível {nivel + 1}</div></div>""",
        unsafe_allow_html=True,
    )

    # Bloco 2: dias de descanso
    slots = "".join(slot_escudo(i < estoque) for i in range(maximo_desc))
    st.markdown(
        f"""<div class="topo"><div class="barra-wrap"><div class="barra-info"><span>XP</span><span>{xp_no_nivel} / {xp_necessario}</span></div><div class="trilho"><div class="preenche" style="width:{pct}%"></div></div></div><div class="nivel">Nív {nivel}<br><span class="titulo-nivel">{titulo_nivel}</span></div><div class="streak">{icone("chama", cor, 18)} {streak_atual}</div></div><div class="dica-premios">{icone("escudo", "#A0A0A0", 13)} {estoque}/{maximo_desc} &nbsp;·&nbsp; toque para ver os prêmios ›</div>""",
        unsafe_allow_html=True,
    )

    # Bloco 3: próximos níveis
    st.markdown('<div class="m-sec">Próximos níveis</div>', unsafe_allow_html=True)
    marcos = dict(gam.ler_titulos(cfg["titulos_marcos"]))
    proximos = list(range(nivel + 1, nivel + 5))
    futuros = [n for n in marcos if n > proximos[-1]]
    if futuros:
        proximos.append(futuros[0])
    linhas = ""
    for n in proximos:
        g = gam.descansos_por_nivel(n)
        falta = max(0, gam.xp_para_nivel(n, cfg["xp_base_nivel"],
                                         cfg["xp_incremento"]) - xp_total)
        premio = f'{icone("escudo", cor, 16)} +{g} Descanso'
        if n in marcos:
            premio += f' <span class="m-pilula-cor">Título: {marcos[n]}</span>'
        linhas += (f'<div class="m-prox"><div class="m-badge">Nív {n}</div>'
                   f'<div class="m-premio">{premio}</div>'
                   f'<div class="m-falta">Faltam {falta} XP</div></div>')
    st.markdown(linhas, unsafe_allow_html=True)

    # Títulos
    st.markdown('<div class="m-sec">Títulos</div>', unsafe_allow_html=True)
    tit = ""
    for n, nome_t in gam.ler_titulos(cfg["titulos_marcos"]):
        ok = nivel >= n
        ic = icone("check", cor, 16) if ok else icone("cadeado", "#404040", 16)
        cor_txt = "#F5F5F5" if ok else "#A0A0A0"
        tit += (f'<div class="m-prox"><div class="m-badge">Nív {n}</div>'
                f'<div class="m-premio" style="color:{cor_txt}">{icone("medalha", cor if ok else "#404040", 16)} {nome_t}</div>'
                f'<div>{ic}</div></div>')
    st.markdown(tit, unsafe_allow_html=True)

    if protegidos:
        ultimos = sorted(protegidos, reverse=True)[:5]
        datas = " · ".join(date.fromisoformat(d).strftime("%d/%m") for d in ultimos)
        st.markdown(f'<div class="m-sec">Últimos dias protegidos</div><div class="m-leg">{datas}</div>',
                    unsafe_allow_html=True)


pct = int(100 * xp_no_nivel / xp_necessario)
with st.container(key="card_topo"):
    st.markdown(
        f"""<div class="topo"><div class="barra-wrap"><div class="barra-info"><span>XP</span><span>{xp_no_nivel} / {xp_necessario}</span></div><div class="trilho"><div class="preenche" style="width:{pct}%"></div></div></div><div class="nivel">Nív {nivel}<br><span class="titulo-nivel">{titulo_nivel}</span></div><div class="streak">🔥 {streak_atual}</div></div><div class="dica-premios">🛡️ {estoque}/{maximo_desc} · toque para ver os prêmios ›</div>""",
        unsafe_allow_html=True,
    )
    if st.button("\u200b", key="abrir_premios"):
        dialogo_premios()

# ---------------- CENTRO: METAS ATIVAS ----------------
def ordem_meta(t):
    # Prazo mais próximo primeiro; depois prioridade. Sem prazo vai para o fim.
    return (t["data_prevista"] or "9999-12-31", ORDEM_PRIORIDADE.get(t["prioridade"], 1))


def texto_prazo(t):
    """Devolve (texto, urgente)."""
    if not t["data_prevista"]:
        return "sem prazo", False
    dias = (date.fromisoformat(t["data_prevista"]) - hoje_d).days
    if dias == 0:
        return "⏳ vence hoje", True
    if dias == 1:
        return "amanhã", False
    return f"{dias} dias", False


ativas = sorted([t for t in todas if t["status"] == "pendente"], key=ordem_meta)
meta = int(cfg["meta_diaria"])
feitas_hoje_n = contagem_por_dia.get(hoje, 0)

with st.container(key="card_tarefas"):
    h1, h2 = st.columns([1.7, 1.3], vertical_alignment="center")
    h1.markdown(
        f'<div class="titulo-card" style="margin:0">Metas · {len(ativas)}</div>',
        unsafe_allow_html=True,
    )
    if h2.button("+ Nova", type="primary", width="stretch"):
        dialogo_nova_meta()

    st.caption(f"Concluídas hoje: {feitas_hoje_n}/{meta}")

    if not ativas:
        st.markdown('<div class="tarefa-feita" style="text-decoration:none">'
                    "Nenhuma meta ativa. Toque em “+ Nova”.</div>",
                    unsafe_allow_html=True)

    for t in ativas:
        c1, c2, c3 = st.columns([0.8, 5, 1.7], vertical_alignment="center")
        c1.button("\u200b", key=f"chk_{t['id']}", on_click=concluir,
                  args=(t["id"], t["esforco"]))
        texto, urgente = texto_prazo(t)
        classe = "prazo-urgente" if urgente else "prazo"
        c2.markdown(
            f'<span class="tarefa">{t["titulo"]}</span><br>'
            f'<span class="{classe}">{texto}</span>',
            unsafe_allow_html=True,
        )
        c3.markdown(f'<span class="xp-tag">+{xp_da_tarefa(t["esforco"])} XP</span>',
                    unsafe_allow_html=True)

# ---------------- BASE: GRÁFICO + ANOTAÇÃO ----------------
g1, g2 = st.columns([3, 2])

with g1:
    with st.container(key="card_grafico"):
        st.markdown('<div class="titulo-card">Consistência · últimos 7 dias</div>',
                    unsafe_allow_html=True)
        dias = [hoje_d - timedelta(days=i) for i in range(6, -1, -1)]
        eixo_x = [DIAS_SEMANA[d.weekday()] for d in dias]
        eixo_y = [contagem_por_dia.get(d.isoformat(), 0) for d in dias]

        fig = go.Figure(
            go.Scatter(
                x=eixo_x, y=eixo_y, mode="lines+markers", line_shape="spline",
                line=dict(color=cor, width=4), marker=dict(size=8, color=cor),
                fill="tozeroy", fillcolor=hex_rgba(cor, 0.18),
                hovertemplate="%{x}: %{y} tarefa(s)<extra></extra>",
            )
        )
        fig.update_layout(
            height=230, margin=dict(l=0, r=0, t=5, b=0),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False, font=dict(color="#A0A0A0"),
            xaxis=dict(showgrid=False, showline=False, fixedrange=True),
            yaxis=dict(showgrid=True, gridcolor=tema["borda"], zeroline=False,
                       fixedrange=True, rangemode="tozero", dtick=1),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with g2:
    with st.container(key="card_nota"):
        st.markdown('<div class="titulo-card">Anotação rápida</div>', unsafe_allow_html=True)
        with st.form("form_nota_rapida", clear_on_submit=True):
            texto = st.text_area(
                "Nota", height=110,
                placeholder="Como foi o dia? Uma frase já basta.",
                label_visibility="collapsed",
            )
            if st.form_submit_button("Salvar nota") and texto.strip():
                db.adicionar_anotacao(hoje, texto.strip())
                st.session_state["msg"] = "Nota salva ✍️ (veja em Anotações)"
                st.rerun()
