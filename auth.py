import hashlib
import hmac
import os
import re
import secrets

ITERACOES = 200_000


def gerar_hash(senha):
    """Transforma a senha num texto irreversível (com sal aleatório)."""
    sal = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, ITERACOES)
    return f"{sal.hex()}${h.hex()}"


def verificar_senha(senha, guardado):
    """Confere se a senha digitada bate com o hash guardado."""
    try:
        sal_hex, h_hex = guardado.split("$")
        sal = bytes.fromhex(sal_hex)
        esperado = bytes.fromhex(h_hex)
    except ValueError:
        return False
    h = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, ITERACOES)
    return hmac.compare_digest(h, esperado)


def validar_cadastro(login, senha, senha2):
    """Devolve um texto de erro, ou None se estiver tudo certo."""
    if not re.fullmatch(r"[a-z0-9_]{3,20}", login):
        return "Usuário: 3 a 20 caracteres, só letras minúsculas, números e _."
    if len(senha) < 6:
        return "A senha precisa ter pelo menos 6 caracteres."
    if senha != senha2:
        return "As senhas não são iguais."
    return None

def gerar_token():
    """Código aleatório que fica guardado no navegador."""
    return secrets.token_urlsafe(32)


def hash_token(token):
    """No banco guardamos só o hash do código, nunca o código."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
