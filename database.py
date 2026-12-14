import ssl
from urllib.parse import unquote, urlparse

import threading
import pg8000.dbapi
import pg8000.exceptions
import streamlit as st

CONFIG_PADRAO = {
    "nome_usuario": "Você",
    "xp_facil": "10",
    "xp_medio": "20",
    "xp_dificil": "40",
    "meta_diaria": "3",
}


# ---------- CONEXÃO ----------
def _contexto_ssl():
    """Conexão criptografada. Usa o certificado do Supabase, se o arquivo existir."""
    from pathlib import Path
    cert = Path(__file__).parent / "supabase-ca.crt"
    if cert.exists():
        return ssl.create_default_context(cafile=str(cert))
    # Sem o arquivo: mantém a criptografia, mas não confere a identidade do servidor
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx

@st.cache_resource
def _abrir():
    """Abre uma conexão e a reaproveita entre os cliques."""
    u = urlparse(st.secrets["database"]["url"])
    conn = pg8000.dbapi.connect(
        user=unquote(u.username),
        password=unquote(u.password),
        host=u.hostname,
        port=u.port or 5432,
        database=(u.path or "/postgres").lstrip("/") or "postgres",
        ssl_context=_contexto_ssl(),
        timeout=20,
    )
    conn.autocommit = True
    return conn


_TRAVA = threading.Lock()  # só um comando por vez na conexão compartilhada


def _run(sql, params=(), modo=None):
    """Executa um comando. modo: 'all' (lista), 'one' (uma linha) ou None."""
    with _TRAVA:
        for tentativa in range(2):
            try:
                cur = _abrir().cursor()
                try:
                    cur.execute(sql, list(params))
                    if modo is None:
                        return None
                    colunas = [c[0] for c in cur.description]
                    linhas = [dict(zip(colunas, r)) for r in cur.fetchall()]
                    if modo == "all":
                        return linhas
                    return linhas[0] if linhas else None
                finally:
                    cur.close()
            except (pg8000.exceptions.InterfaceError, OSError):
                _abrir.clear()  # conexão caiu: abre outra e tenta de novo
                if tentativa == 1:
                    raise


def _uid():
    """ID de quem está logado nesta sessão do navegador."""
    return st.session_state["usuario_id"]

# ---------- CRIAÇÃO DAS TABELAS ----------

@st.cache_resource
def _criar_uma_vez():
    comandos = [
        """CREATE TABLE IF NOT EXISTS usuarios (
            id SERIAL PRIMARY KEY,
            login TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            criado_em TIMESTAMP DEFAULT NOW())""",
        """CREATE TABLE IF NOT EXISTS areas (
            id SERIAL PRIMARY KEY,
            nome TEXT NOT NULL,
            emoji TEXT DEFAULT '📌',
            cor TEXT DEFAULT '#4F8BF9',
            usuario_id INTEGER NOT NULL,
            UNIQUE (usuario_id, nome))""",
        """CREATE TABLE IF NOT EXISTS configuracoes (
            usuario_id INTEGER NOT NULL,
            chave TEXT NOT NULL,
            valor TEXT,
            PRIMARY KEY (usuario_id, chave))""",
        """CREATE TABLE IF NOT EXISTS objetivos (
            id SERIAL PRIMARY KEY,
            area_id INTEGER NOT NULL,
            titulo TEXT NOT NULL,
            prazo TEXT,
            meta TEXT,
            usuario_id INTEGER NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS tarefas (
            id SERIAL PRIMARY KEY,
            objetivo_id INTEGER NOT NULL,
            titulo TEXT NOT NULL,
            esforco TEXT DEFAULT 'médio',
            status TEXT DEFAULT 'pendente',
            data_conclusao TEXT,
            prioridade TEXT DEFAULT 'média',
            data_prevista TEXT,
            xp_perdido INTEGER DEFAULT 0,
            usuario_id INTEGER NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS anotacoes (
            id SERIAL PRIMARY KEY,
            data TEXT NOT NULL,
            texto TEXT NOT NULL,
            area_id INTEGER,
            fixada INTEGER DEFAULT 0,
            usuario_id INTEGER NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS recorrentes (
            id SERIAL PRIMARY KEY,
            titulo TEXT NOT NULL,
            esforco TEXT DEFAULT 'médio',
            dias TEXT NOT NULL,
            ativa INTEGER DEFAULT 1,
            ultima_geracao TEXT,
            usuario_id INTEGER NOT NULL)""",
        "ALTER TABLE anotacoes ADD COLUMN IF NOT EXISTS cor TEXT",
         """CREATE TABLE IF NOT EXISTS sessoes (
            id SERIAL PRIMARY KEY,
            usuario_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            expira_em TIMESTAMP NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS i_tarefas_u ON tarefas (usuario_id, status)",
        "CREATE INDEX IF NOT EXISTS i_notas_u ON anotacoes (usuario_id)",
    ]
    for c in comandos:
        _run(c)
    return True


def criar_tabelas():
    _criar_uma_vez()  # roda só uma vez por servidor, não a cada clique


# Mantidas só para o app.py continuar funcionando sem mudanças
def criar_tabela_anotacoes():
    pass


def criar_colunas_prazo():
    pass


def criar_tabela_recorrentes():
    pass


# ---------- USUÁRIOS ----------

def contar_usuarios():
    return _run("SELECT COUNT(*) AS n FROM usuarios", modo="one")["n"]


def buscar_usuario(login):
    return _run("SELECT * FROM usuarios WHERE login = %s", (login,), "one")


def criar_usuario(login, senha_hash):
    """Devolve o id do novo usuário, ou None se o login já existir."""
    try:
        r = _run(
            "INSERT INTO usuarios (login, senha_hash) VALUES (%s, %s) RETURNING id",
            (login, senha_hash), "one",
        )
        return r["id"]
    except pg8000.exceptions.DatabaseError as e:
        if "23505" in str(e):  # código do Postgres para "já existe"
            return None
        raise


def adotar_dados_antigos(uid):
    pass  # no banco online não há dados antigos sem dono


# ---------- CONFIGURAÇÕES ----------

def obter_config():
    linhas = _run(
        "SELECT chave, valor FROM configuracoes WHERE usuario_id = %s",
        (_uid(),), "all",
    )
    return {**CONFIG_PADRAO, **{l["chave"]: l["valor"] for l in linhas}}


def salvar_config(chave, valor):
    _run(
        "INSERT INTO configuracoes (usuario_id, chave, valor) VALUES (%s, %s, %s) "
        "ON CONFLICT (usuario_id, chave) DO UPDATE SET valor = EXCLUDED.valor",
        (_uid(), chave, str(valor)),
    )


# ---------- ÁREAS ----------

def adicionar_area(nome, emoji="📌", cor="#4F8BF9"):
    _run(
        "INSERT INTO areas (nome, emoji, cor, usuario_id) VALUES (%s, %s, %s, %s) "
        "ON CONFLICT (usuario_id, nome) DO NOTHING",
        (nome, emoji, cor, _uid()),
    )


def listar_areas():
    return _run("SELECT * FROM areas WHERE usuario_id = %s ORDER BY id", (_uid(),), "all")


def atualizar_area(area_id, nome, emoji, cor):
    _run(
        "UPDATE areas SET nome = %s, emoji = %s, cor = %s WHERE id = %s AND usuario_id = %s",
        (nome, emoji, cor, area_id, _uid()),
    )


def apagar_area(area_id):
    """Apaga a área e tudo que está dentro dela."""
    u = _uid()
    _run(
        "DELETE FROM tarefas WHERE usuario_id = %s AND objetivo_id IN "
        "(SELECT id FROM objetivos WHERE area_id = %s AND usuario_id = %s)",
        (u, area_id, u),
    )
    _run("DELETE FROM objetivos WHERE area_id = %s AND usuario_id = %s", (area_id, u))
    _run("DELETE FROM areas WHERE id = %s AND usuario_id = %s", (area_id, u))


# ---------- OBJETIVOS ----------

def adicionar_objetivo(area_id, titulo, prazo, meta):
    _run(
        "INSERT INTO objetivos (area_id, titulo, prazo, meta, usuario_id) "
        "VALUES (%s, %s, %s, %s, %s)",
        (area_id, titulo, prazo, meta, _uid()),
    )


def listar_objetivos():
    return _run("SELECT * FROM objetivos WHERE usuario_id = %s ORDER BY id", (_uid(),), "all")


def apagar_objetivo(objetivo_id):
    u = _uid()
    _run("DELETE FROM tarefas WHERE objetivo_id = %s AND usuario_id = %s", (objetivo_id, u))
    _run("DELETE FROM objetivos WHERE id = %s AND usuario_id = %s", (objetivo_id, u))


# ---------- TAREFAS ----------

def adicionar_tarefa(objetivo_id, titulo, esforco="médio",
                     prioridade="média", data_prevista=None):
    _run(
        "INSERT INTO tarefas (objetivo_id, titulo, esforco, prioridade, "
        "data_prevista, usuario_id) VALUES (%s, %s, %s, %s, %s, %s)",
        (objetivo_id, titulo, esforco, prioridade, data_prevista, _uid()),
    )


def listar_tarefas(status=None):
    if status:
        return _run(
            "SELECT * FROM tarefas WHERE usuario_id = %s AND status = %s ORDER BY id",
            (_uid(), status), "all",
        )
    return _run("SELECT * FROM tarefas WHERE usuario_id = %s ORDER BY id", (_uid(),), "all")


def atualizar_tarefa(tarefa_id, titulo, esforco, prioridade, data_prevista):
    _run(
        "UPDATE tarefas SET titulo = %s, esforco = %s, prioridade = %s, "
        "data_prevista = %s WHERE id = %s AND usuario_id = %s",
        (titulo, esforco, prioridade, data_prevista, tarefa_id, _uid()),
    )


def concluir_tarefa(tarefa_id, data):
    _run(
        "UPDATE tarefas SET status = 'concluída', data_conclusao = %s "
        "WHERE id = %s AND usuario_id = %s",
        (data, tarefa_id, _uid()),
    )


def apagar_tarefa(tarefa_id):
    _run("DELETE FROM tarefas WHERE id = %s AND usuario_id = %s", (tarefa_id, _uid()))


def reativar_tarefa(tarefa_id, novo_prazo):
    _run(
        "UPDATE tarefas SET status = 'pendente', data_conclusao = NULL, "
        "xp_perdido = 0, data_prevista = %s WHERE id = %s AND usuario_id = %s",
        (novo_prazo, tarefa_id, _uid()),
    )


# ---------- PRAZOS E EXPIRAÇÃO ----------

def expirar_tarefas(hoje, xp_por_esforco, penalidade_desde, protegidos=()):
    """Marca como 'expirada' toda meta pendente cujo prazo já passou."""
    vencidas = _run(
        "SELECT * FROM tarefas WHERE usuario_id = %s AND status = 'pendente' "
        "AND data_prevista IS NOT NULL AND data_prevista <> '' "
        "AND data_prevista < %s",
        (_uid(), hoje), "all",
    )
    resultado = []
    for t in vencidas:
        protegida = t["data_prevista"] in protegidos
        antiga = t["data_prevista"] < penalidade_desde
        xp = 0 if (protegida or antiga) else xp_por_esforco.get(t["esforco"], 0)
        _run(
            "UPDATE tarefas SET status = 'expirada', xp_perdido = %s WHERE id = %s",
            (xp, t["id"]),
        )
        resultado.append({"titulo": t["titulo"], "xp": xp})
    return resultado


def total_xp_perdido():
    r = _run(
        "SELECT COALESCE(SUM(xp_perdido), 0) AS total FROM tarefas "
        "WHERE usuario_id = %s AND status = 'expirada'",
        (_uid(),), "one",
    )
    return int(r["total"])


# ---------- ANOTAÇÕES ----------

def adicionar_anotacao(data, texto, area_id=None, cor=None):
    _run(
        "INSERT INTO anotacoes (data, texto, area_id, cor, usuario_id) "
        "VALUES (%s, %s, %s, %s, %s)",
        (data, texto, area_id, cor, _uid()),
    )


def listar_anotacoes(busca="", area_id=None, ordem="recentes"):
    sql = "SELECT * FROM anotacoes WHERE usuario_id = %s AND texto ILIKE %s"
    params = [_uid(), f"%{busca}%"]
    if area_id:
        sql += " AND area_id = %s"
        params.append(area_id)
    direcao = "ASC" if ordem == "antigas" else "DESC"
    sql += f" ORDER BY fixada DESC, data {direcao}, id {direcao}"
    return _run(sql, params, "all")

def atualizar_anotacao(nota_id, texto, area_id=None, cor=None):
    _run(
        "UPDATE anotacoes SET texto = %s, area_id = %s, cor = %s "
        "WHERE id = %s AND usuario_id = %s",
        (texto, area_id, cor, nota_id, _uid()),
    )

def alternar_fixada(nota_id):
    _run(
        "UPDATE anotacoes SET fixada = 1 - COALESCE(fixada, 0) "
        "WHERE id = %s AND usuario_id = %s",
        (nota_id, _uid()),
    )


def apagar_anotacao(nota_id):
    _run("DELETE FROM anotacoes WHERE id = %s AND usuario_id = %s", (nota_id, _uid()))


# ---------- ROTINAS (METAS RECORRENTES) ----------

def adicionar_recorrente(titulo, esforco, dias):
    """dias é um texto como '0,2,4' (0 = segunda ... 6 = domingo)."""
    _run(
        "INSERT INTO recorrentes (titulo, esforco, dias, usuario_id) VALUES (%s, %s, %s, %s)",
        (titulo, esforco, dias, _uid()),
    )


def listar_recorrentes():
    return _run("SELECT * FROM recorrentes WHERE usuario_id = %s ORDER BY id", (_uid(),), "all")


def atualizar_recorrente(rid, titulo, esforco, dias):
    _run(
        "UPDATE recorrentes SET titulo = %s, esforco = %s, dias = %s "
        "WHERE id = %s AND usuario_id = %s",
        (titulo, esforco, dias, rid, _uid()),
    )


def alternar_recorrente(rid):
    _run(
        "UPDATE recorrentes SET ativa = 1 - COALESCE(ativa, 1) "
        "WHERE id = %s AND usuario_id = %s",
        (rid, _uid()),
    )


def apagar_recorrente(rid):
    _run("DELETE FROM recorrentes WHERE id = %s AND usuario_id = %s", (rid, _uid()))


def recorrentes_para_gerar(hoje, dia_semana):
    """Rotinas ativas que valem para hoje e ainda não geraram a meta do dia."""
    linhas = _run(
        "SELECT * FROM recorrentes WHERE usuario_id = %s AND ativa = 1 "
        "AND (ultima_geracao IS NULL OR ultima_geracao <> %s)",
        (_uid(), hoje), "all",
    )
    return [r for r in linhas if str(dia_semana) in r["dias"].split(",")]


def marcar_gerada(rid, hoje):
    _run(
        "UPDATE recorrentes SET ultima_geracao = %s WHERE id = %s AND usuario_id = %s",
        (hoje, rid, _uid()),
    )

# ---------- SESSÕES (MANTER CONECTADO) ----------

def criar_sessao(uid, token_hash, dias=30):
    _run("DELETE FROM sessoes WHERE expira_em < NOW()")  # limpa as vencidas
    _run(
        "INSERT INTO sessoes (usuario_id, token_hash, expira_em) "
        "VALUES (%s, %s, NOW() + (%s * INTERVAL '1 day'))",
        (uid, token_hash, dias),
    )


def buscar_sessao(token_hash):
    """Devolve o id do usuário se o código existe e não venceu."""
    r = _run(
        "SELECT usuario_id FROM sessoes WHERE token_hash = %s AND expira_em > NOW()",
        (token_hash,), "one",
    )
    return r["usuario_id"] if r else None


def apagar_sessao(token_hash):
    _run("DELETE FROM sessoes WHERE token_hash = %s", (token_hash,))
