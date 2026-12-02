"""Seleção de personalidade pelo perfil validado no servidor."""
from pathlib import Path

BASE = Path(__file__).resolve().parent
PERFIS = ('investidor', 'assessor', 'gestor', 'gerente')

def carregar_personalidade(perfil):
    if perfil not in PERFIS:
        raise ValueError('Perfil de personalidade inválido')
    comum = (BASE / 'personalidade.txt').read_text(encoding='utf-8')
    especifica = (BASE / 'personalidades' / (perfil + '.txt')).read_text(encoding='utf-8')
    return comum + '\n\n' + especifica
