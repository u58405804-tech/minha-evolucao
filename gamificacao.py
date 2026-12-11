from datetime import date, timedelta

# Valores iniciais (o usuário muda depois em Configurações)
TITULOS_PADRAO = "1:Iniciante,5:Aprendiz,10:Mestre do Progresso,20:Veterano,30:Lenda"
PADRAO = {
    "descanso_max": "3",
    "titulos_marcos": TITULOS_PADRAO,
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


def ler_titulos(texto):
    """Lê '1:Iniciante,5:Aprendiz' e devolve [(1, 'Iniciante'), (5, 'Aprendiz')]."""
    marcos = []
    for parte in (texto or "").split(","):
        if ":" not in parte:
            continue
        n, nome = parte.split(":", 1)
        try:
            n = int(n.strip())
        except ValueError:
            continue
        if n >= 1 and nome.strip():
            marcos.append((n, nome.strip()))
    return sorted(marcos) if marcos else ler_titulos(TITULOS_PADRAO)


def titulo_do_nivel(nivel, texto):
    atual = ""
    for n, nome in ler_titulos(texto):
        if nivel >= n:
            atual = nome
    return atual


def xp_para_nivel(nivel, base, incremento):
    """XP total acumulado necessário para chegar a esse nível."""
    base = max(int(base), 1)
    incremento = max(int(incremento), 0)
    return sum(base + (k - 1) * incremento for k in range(1, nivel))


def descansos_por_nivel(n):
    return 1 + (1 if n % 5 == 0 else 0)


def descansos_por_subida(de_nivel, para_nivel):
    return sum(descansos_por_nivel(n) for n in range(de_nivel + 1, para_nivel + 1))


def processar_descansos(hoje, ultimo_check, estoque, protegidos, contagem,
                        datas_com_prazo, minimo):
    """Gasta descansos nos dias que terminaram sem cumprir o mínimo.

    Devolve (estoque, protegidos, novos_dias_protegidos, novo_ultimo_check).
    """
    ontem = hoje - timedelta(days=1)
    protegidos = set(protegidos)
    novos = []
    if ultimo_check is None:  # primeira vez: não mexe no passado
        return estoque, protegidos, novos, ontem

    base = dict(contagem)
    for p in protegidos:
        base[p] = max(base.get(p, 0), minimo)

    dia = max(ultimo_check + timedelta(days=1), ontem - timedelta(days=60))
    while dia <= ontem:
        iso = dia.isoformat()
        if base.get(iso, 0) < minimo and estoque > 0:
            # ofensiva que terminava no dia anterior
            seq, d = 0, dia - timedelta(days=1)
            while base.get(d.isoformat(), 0) >= minimo:
                seq += 1
                d -= timedelta(days=1)
            if seq > 0 or iso in datas_com_prazo:
                estoque -= 1
                protegidos.add(iso)
                base[iso] = minimo
                novos.append(iso)
        dia += timedelta(days=1)
    return estoque, protegidos, novos, ontem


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
