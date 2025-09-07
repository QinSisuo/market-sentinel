
import re

def is_crypto(sym: str) -> bool:
    s = sym.upper()
    return s.endswith("-USD") or s.endswith("USDT") or s in {"BTC","ETH","SOL","BNB","XRP","DOGE","ADA"}

def is_cn_stock(sym: str) -> bool:
    s = sym.upper()
    return bool(re.fullmatch(r"\d{6}", s)) or s.endswith((".SS",".SH",".SZ"))

def is_hk_stock(sym: str) -> bool:
    s = sym.upper()
    return bool(re.fullmatch(r"\d{5}", s)) or s.endswith(".HK")

def tz_for_symbol(sym: str, tzmap: dict[str,str]) -> str:
    if is_crypto(sym): return tzmap.get("crypto", tzmap.get("default","UTC"))
    if is_cn_stock(sym): return tzmap.get("cn", tzmap.get("default","UTC"))
    if is_hk_stock(sym): return tzmap.get("hk", tzmap.get("default","UTC"))
    return tzmap.get("us", tzmap.get("default","UTC"))

def map_to_binance(sym: str) -> str | None:
    s = sym.upper().strip()
    direct = {"BTC":"BTCUSDT","ETH":"ETHUSDT","SOL":"SOLUSDT","BNB":"BNBUSDT","XRP":"XRPUSDT","ADA":"ADAUSDT","DOGE":"DOGEUSDT"}
    if s in direct: return direct[s]
    s = s.replace("/", "-").replace(" ", "")
    if s.endswith("-USDT"):
        base = s[:-5]; return f"{base}USDT"
    if s.endswith("USDT"):
        base = s[:-4].replace("-",""); return f"{base}USDT"
    if s.endswith("-USD"):
        base = s[:-4]; return f"{base}USDT"
    if s.endswith("USD"):
        base = s[:-3].replace("-",""); return f"{base}USDT"
    if s.endswith("USDT") and "-" not in s: return s
    return None

def map_to_yahoo(sym: str) -> str | None:
    s = sym.strip().upper()
    if s.endswith((".SS",".SH",".SZ",".HK")): return s
    if re.fullmatch(r"\d{6}", s):
        if s.startswith(("600","601","603","605","688")): return f"{s}.SS"
        return f"{s}.SZ"
    if re.fullmatch(r"\d{5}", s): return f"{s}.HK"
    return s  # e.g. AAPL
