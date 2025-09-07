"""
数据获取模块 - 基于原始bot_1m_binance.py的数据获取函数
"""
import datetime as dt
import requests
import pandas as pd
import yfinance as yf
import time
from config.settings import BINANCE_BASE, HTTP_TIMEOUT, YF_INTERVAL, YF_PERIOD

def is_crypto(sym: str) -> bool:
    """判断是否为加密货币"""
    s = sym.upper()
    # 认为含有 USD/USDT 或常见币名即为加密
    return s.endswith("-USD") or s.endswith("USDT") or s in ("BTC","ETH","SOL","BNB","XRP","DOGE","ADA")

def is_cn_stock(sym: str) -> bool:
    """识别 A 股常见 yfinance 代码后缀"""
    s = sym.upper().strip()
    return s.endswith(".SS") or s.endswith(".SH") or s.endswith(".SZ")

def is_us_stock(sym: str) -> bool:
    """粗略判断美股"""
    s = sym.upper().strip()
    # 常见非美股后缀
    if s.endswith((".SS", ".SH", ".SZ", ".HK")):
        return False
    # 只要不是包含明显的交易所后缀，就当作美股（适合联调）
    return True

def map_to_binance(sym: str) -> str | None:
    """将用户输入的加密代码映射为 Binance 交易对"""
    s = sym.upper().strip()

    # 常见币名直连 USDT
    direct = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT",
              "BNB": "BNBUSDT", "XRP": "XRPUSDT", "ADA": "ADAUSDT",
              "DOGE": "DOGEUSDT"}
    if s in direct:
        return direct[s]

    # 统一分隔符：支持 -, /, 空格
    s = s.replace("/", "-").replace(" ", "")

    # 处理以 USD/USDT 结尾的写法（带不带横杠都行）
    if s.endswith("-USDT"):
        base = s[:-5]  # 去掉 "-USDT"
        return f"{base}USDT"
    if s.endswith("USDT"):
        base = s[:-4]
        # 可能是 "BTC-USDT" 被上面漏掉的情况（理论上不会到这，但做兜底）
        base = base.replace("-", "")
        return f"{base}USDT"

    if s.endswith("-USD"):
        base = s[:-4]  # 去掉 "-USD"
        return f"{base}USDT"
    if s.endswith("USD"):
        base = s[:-3]
        base = base.replace("-", "")
        return f"{base}USDT"

    # 已经是无分隔的 "BTCUSDT" 之类
    if s.endswith("USDT") and "-" not in s:
        return s

    # 其它未知格式：返回 None 让上层走 yfinance（股票）
    return None

def fetch_binance_1m(symbols: list[str]) -> dict[str, pd.DataFrame]:
    """获取Binance 1分钟K线数据"""
    out = {}
    for sym in symbols:
        bs = map_to_binance(sym)
        if not bs: 
            continue
        url = f"{BINANCE_BASE}/api/v3/klines"
        params = {"symbol": bs, "interval": "1m", "limit": 500}
        try:
            r = requests.get(url, params=params, timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            arr = r.json()
            if not isinstance(arr, list) or not arr:
                continue
            rows = []
            for k in arr:
                rows.append({
                    "ts": dt.datetime.utcfromtimestamp(k[0]/1000.0).replace(tzinfo=dt.timezone.utc),
                    "Open": float(k[1]), "High": float(k[2]),
                    "Low": float(k[3]),  "Close": float(k[4]),
                    "Volume": float(k[5]),
                })
            df = pd.DataFrame(rows)
            df.set_index(pd.to_datetime(df["ts"]), inplace=True)
            out[sym] = df[["Open","High","Low","Close","Volume"]]
        except Exception as e:
            print(f"binance error {sym}: {e}")
    return out

def fetch_yf_1m(symbols: list[str]) -> dict[str, pd.DataFrame]:
    """获取Yahoo Finance 1分钟K线数据（仅股票）"""
    # 仅股票；若网络不通可能报错，但不会影响加密
    out = {}
    if not symbols:
        return out
    
    # 逐个获取，避免批量请求被限制
    for i, sym in enumerate(symbols):
        try:
            print(f"正在获取 {sym} 的股票数据...")
            
            # 添加延迟避免API限制
            if i > 0:
                time.sleep(1)  # 每个请求间隔1秒
            
            data = yf.download(sym, period=YF_PERIOD, interval=YF_INTERVAL,
                              progress=False, auto_adjust=False, threads=False)
            
            if data is not None and not data.empty:
                df = data.dropna()
                if not df.empty:
                    out[sym] = df
                    print(f"成功获取 {sym} 数据: {len(df)} 条记录")
                else:
                    print(f"警告: {sym} 数据为空")
            else:
                print(f"警告: 无法获取 {sym} 的数据")
                
        except Exception as e:
            print(f"获取 {sym} 数据时出错: {e}")
            # 如果是API限制，等待更长时间
            if "Too Many Requests" in str(e) or "JSONDecodeError" in str(e):
                print("检测到API限制，等待5秒后继续...")
                time.sleep(5)
                # 尝试重试一次
                try:
                    data = yf.download(sym, period=YF_PERIOD, interval=YF_INTERVAL,
                                      progress=False, auto_adjust=False, threads=False)
                    if data is not None and not data.empty:
                        df = data.dropna()
                        if not df.empty:
                            out[sym] = df
                            print(f"重试成功获取 {sym} 数据: {len(df)} 条记录")
                except Exception as retry_e:
                    print(f"重试失败: {retry_e}")
                    break  # 如果重试也失败，停止获取更多股票数据
            continue
    
    return out
