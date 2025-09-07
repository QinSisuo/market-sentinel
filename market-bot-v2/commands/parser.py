"""
命令解析模块 - 基于原始bot_1m_binance.py的符号解析函数
"""
import re

def parse_symbols(args: tuple[str, ...]) -> list[str]:
    """解析用户输入的交易品种符号"""
    raw = " ".join(args)
    cleaned = re.sub(r"[，,;；]+", " ", raw)
    syms = [s.upper().strip() for s in cleaned.split() if s.strip()]
    ok, seen, out = [], set(), []
    for s in syms:
        # 仅允许 A-Z 0-9 - .（防止 !WATCH 混入）
        if re.fullmatch(r"[A-Z0-9\-\.]+", s):
            ok.append(s)
    for s in ok:
        if s not in seen:
            seen.add(s); out.append(s)
    return out[:100]
