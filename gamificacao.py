from datetime import date, timedelta

# Valores iniciais (o usuário muda depois em Configurações)
PADRAO = {
    "xp_base_nivel": "100",       # XP para sair do nível 1
    "xp_incremento": "50",        # quanto cada nível seguinte fica mais difícil
    "minimo_streak": "1",         # tarefas por dia para manter o streak
    "titulos_nivel": "Iniciante,Aprendiz,Praticante,Especialista,Mestre,Lenda",
}


def calcular_nivel(xp, base, incremento):
    """Devolve (nivel, xp_dentro_do_nivel, xp_necessario_para_o_proximo)."""
    base = max(int(base), 1)
    incremento = max(int(incremento), 0)
    nivel = 1
    restante = xp
    necessario = base
    while restante >= necessario:
        restante -= necessario
        nivel += 1
        necessario = base + (nivel - 1) * incremento
    return nivel, restante, necessario


def titulo_do_nivel(nivel, titulos_texto):
    """Cada 5 níveis muda o título (ex.: Iniciante, Aprendiz...)."""
    titulos = [t.strip() for t in titulos_texto.split(",") if t.strip()]
    if not titulos:
        return ""
    indice = min((nivel - 1) // 5, len(titulos) - 1)
    return titulos[indice]


def calcular_streaks(contagem_por_dia, minimo, hoje):
    """Devolve (streak_atual, melhor_streak).

    contagem_por_dia: dict como {"2026-11-29": 3, ...}
    O streak atual não quebra se você ainda não fez nada HOJE,
    ele só quebra quando o dia termina sem cumprir o mínimo.
    """
    dias_ok = set()
    for dia, qtd in contagem_por_dia.items():
        if qtd >= minimo:
            dias_ok.add(date.fromisoformat(dia))

    # streak atual
    atual = 0
    cursor = hoje if hoje in dias_ok else hoje - timedelta(days=1)
    while cursor in dias_ok:
        atual += 1
        cursor -= timedelta(days=1)

    # melhor streak
    melhor = 0
    sequencia = 0
    anterior = None
    for dia in sorted(dias_ok):
        if anterior and (dia - anterior).days == 1:
            sequencia += 1
        else:
            sequencia = 1
        melhor = max(melhor, sequencia)
        anterior = dia

    return atual, max(melhor, atual)


# Conquistas: id, emoji, nome, descrição e a regra para desbloquear.
# "s" é um dicionário com as estatísticas do usuário.
CONQUISTAS = [
    {"id": "primeira", "emoji": "🌱", "nome": "Primeiro passo",
     "desc": "Conclua 1 tarefa", "check": lambda s: s["total_concluidas"] >= 1},
    {"id": "dez", "emoji": "✋", "nome": "Pegando ritmo",
     "desc": "Conclua 10 tarefas", "check": lambda s: s["total_concluidas"] >= 10},
    {"id": "cinquenta", "emoji": "💪", "nome": "Imparável",
     "desc": "Conclua 50 tarefas", "check": lambda s: s["total_concluidas"] >= 50},
    {"id": "cem", "emoji": "🏆", "nome": "Centurião",
     "desc": "Conclua 100 tarefas", "check": lambda s: s["total_concluidas"] >= 100},
    {"id": "streak3", "emoji": "🔥", "nome": "Esquentando",
     "desc": "3 dias seguidos", "check": lambda s: s["melhor_streak"] >= 3},
    {"id": "streak7", "emoji": "⚡", "nome": "Semana perfeita",
     "desc": "7 dias seguidos", "check": lambda s: s["melhor_streak"] >= 7},
    {"id": "streak30", "emoji": "🌋", "nome": "Hábito de ferro",
     "desc": "30 dias seguidos", "check": lambda s: s["melhor_streak"] >= 30},
    {"id": "nivel5", "emoji": "⭐", "nome": "Nível 5",
     "desc": "Chegue ao nível 5", "check": lambda s: s["nivel"] >= 5},
    {"id": "nivel10", "emoji": "🌟", "nome": "Nível 10",
     "desc": "Chegue ao nível 10", "check": lambda s: s["nivel"] >= 10},
    {"id": "objetivo", "emoji": "🎯", "nome": "Objetivo cumprido",
     "desc": "Conclua todas as tarefas de um objetivo",
     "check": lambda s: s["objetivos_concluidos"] >= 1},
    {"id": "dificil", "emoji": "🧗", "nome": "Desafiante",
     "desc": "Conclua 5 tarefas difíceis",
     "check": lambda s: s["dificeis"] >= 5},
    {"id": "meta_dia", "emoji": "📈", "nome": "Dia produtivo",
     "desc": "Bata a meta diária",
     "check": lambda s: s["concluidas_hoje"] >= s["meta_diaria"]},
]