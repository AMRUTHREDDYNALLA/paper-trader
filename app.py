import os, time, threading, logging, hmac, base64
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import yfinance as yf
from flask import Flask, jsonify, render_template, request, Response
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, select, desc
from sqlalchemy.orm import declarative_base, sessionmaker

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("papertrader")
app = Flask(__name__)
IST = ZoneInfo("Asia/Kolkata")
STARTING_CASH = float(os.getenv("STARTING_CASH", "1000000"))
OBSERVATION_DAYS = int(os.getenv("OBSERVATION_DAYS", "28"))
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "86400"))
MAX_POSITIONS = int(os.getenv("MAX_POSITIONS", "5"))
RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", "0.01"))
DB_URL = os.getenv("DATABASE_URL", "sqlite:///papertrader.db")
if DB_URL.startswith("postgres://"):
    DB_URL = DB_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DB_URL.startswith("postgresql://"):
    DB_URL = DB_URL.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {}, pool_pre_ping=True)
Session = sessionmaker(bind=engine, expire_on_commit=False)
Base = declarative_base()

class Setting(Base):
    __tablename__ = "settings"
    key = Column(String, primary_key=True)
    value = Column(Text, nullable=False)

class Quote(Base):
    __tablename__ = "quotes"
    id = Column(Integer, primary_key=True)
    symbol = Column(String, index=True)
    exchange = Column(String)
    price = Column(Float)
    captured_at = Column(DateTime(timezone=True), index=True)

class ShadowTrade(Base):
    __tablename__ = "shadow_trades"
    id = Column(Integer, primary_key=True)
    symbol = Column(String, index=True)
    side = Column(String)
    entry = Column(Float)
    exit = Column(Float, nullable=True)
    quantity = Column(Float)
    pnl = Column(Float, default=0)
    status = Column(String, default="OPEN")
    opened_at = Column(DateTime(timezone=True))
    closed_at = Column(DateTime(timezone=True), nullable=True)
    reason = Column(Text)

class PaperTrade(Base):
    __tablename__ = "paper_trades"
    id = Column(Integer, primary_key=True)
    symbol = Column(String, index=True)
    side = Column(String)
    price = Column(Float)
    quantity = Column(Float)
    value = Column(Float)
    pnl = Column(Float, default=0)
    executed_at = Column(DateTime(timezone=True))
    reason = Column(Text)

class Position(Base):
    __tablename__ = "positions"
    symbol = Column(String, primary_key=True)
    quantity = Column(Float, default=0)
    avg_price = Column(Float, default=0)

Base.metadata.create_all(engine)

# Watchlist contains liquid, widely followed NSE names and their BSE-listed counterparts.
WATCHLIST = [
    ("RELIANCE.NS","NSE"),("TCS.NS","NSE"),("HDFCBANK.NS","NSE"),("ICICIBANK.NS","NSE"),
    ("INFY.NS","NSE"),("ITC.NS","NSE"),("SBIN.NS","NSE"),("BHARTIARTL.NS","NSE"),
    ("LT.NS","NSE"),("AXISBANK.NS","NSE"),("KOTAKBANK.NS","NSE"),("HINDUNILVR.NS","NSE"),
    ("BAJFINANCE.NS","NSE"),("MARUTI.NS","NSE"),("SUNPHARMA.NS","NSE"),("TATAMOTORS.NS","NSE"),
    ("TATASTEEL.NS","NSE"),("NTPC.NS","NSE"),("POWERGRID.NS","NSE"),("ONGC.NS","NSE"),
    ("RELIANCE.BO","BSE"),("TCS.BO","BSE"),("HDFCBANK.BO","BSE"),("ICICIBANK.BO","BSE"),
    ("INFY.BO","BSE"),("ITC.BO","BSE"),("SBIN.BO","BSE"),("BHARTIARTL.BO","BSE"),
    ("LT.BO","BSE"),("AXISBANK.BO","BSE")
]
worker_lock = threading.Lock()
worker_started = False

@app.before_request
def require_private_access():
    password = os.getenv("APP_PASSWORD", "")
    if not password:
        return None
    header = request.headers.get("Authorization", "")
    if header.startswith("Basic "):
        try:
            decoded = base64.b64decode(header.split(" ",1)[1]).decode("utf-8")
            supplied = decoded.split(":",1)[1] if ":" in decoded else ""
            if hmac.compare_digest(supplied, password):
                return None
        except Exception:
            pass
    return Response("Authentication required", 401, {"WWW-Authenticate": 'Basic realm="Private Paper Trader"'})

def now_utc():
    return datetime.now(timezone.utc)

def get_setting(db, key, default=None):
    row = db.get(Setting, key)
    return row.value if row else default

def put_setting(db, key, value):
    row = db.get(Setting, key)
    if row is None:
        db.add(Setting(key=key, value=str(value)))
    else:
        row.value = str(value)

def market_snapshot(symbol):
    try:
        ticker = yf.Ticker(symbol)
        # Indicators use daily candles; the tradable paper quote prefers the
        # latest available one-minute intraday candle from Yahoo Finance.
        hist = ticker.history(period="3mo", interval="1d", auto_adjust=True)
        if hist is None or len(hist) < 25:
            return None
        close = hist["Close"].dropna()
        if len(close) < 25:
            return None
        price = float(close.iloc[-1])
        try:
            intraday = ticker.history(period="1d", interval="1m", auto_adjust=True, prepost=False)
            if intraday is not None and not intraday.empty:
                live_close = intraday["Close"].dropna()
                if not live_close.empty:
                    price = float(live_close.iloc[-1])
        except Exception as feed_exc:
            log.warning("Intraday feed unavailable for %s; using last daily close: %s", symbol, feed_exc)
        sma20 = float(close.tail(20).mean())
        sma50 = float(close.tail(50).mean()) if len(close) >= 50 else float(close.mean())
        ret5 = float(price / close.iloc[-6] - 1) if len(close) >= 6 else 0
        ret20 = float(price / close.iloc[-21] - 1) if len(close) >= 21 else 0
        delta = close.diff()
        gain = delta.clip(lower=0).tail(14).mean()
        loss = (-delta.clip(upper=0)).tail(14).mean()
        rsi = 50.0 if loss == 0 else float(100 - (100 / (1 + gain / loss)))
        return {"symbol":symbol,"price":price,"sma20":sma20,"sma50":sma50,"ret5":ret5,"ret20":ret20,"rsi":rsi}
    except Exception as exc:
        log.warning("Quote failed for %s: %s", symbol, exc)
        return None

def signal_for(s):
    # Transparent baseline strategy; this is not a trained ML model or a forecast.
    if s["price"] > s["sma20"] > s["sma50"] and 45 <= s["rsi"] <= 68 and s["ret5"] > 0:
        return "BUY", "Uptrend: price above 20/50-day averages, positive 5-day momentum, RSI not stretched."
    if s["price"] < s["sma20"] or s["rsi"] >= 75:
        return "EXIT", "Trend weakened or momentum became overextended."
    return "HOLD", "No qualifying entry or exit condition."

def update_shadow(db, snap, now):
    symbol = snap["symbol"]
    open_trade = db.scalar(select(ShadowTrade).where(ShadowTrade.symbol==symbol, ShadowTrade.status=="OPEN"))
    action, reason = signal_for(snap)
    if open_trade:
        stop = open_trade.entry * 0.95
        target = open_trade.entry * 1.10
        if snap["price"] <= stop or snap["price"] >= target or action == "EXIT":
            open_trade.exit = snap["price"]
            open_trade.pnl = (snap["price"] - open_trade.entry) * open_trade.quantity
            open_trade.status = "CLOSED"
            open_trade.closed_at = now
    elif action == "BUY":
        db.add(ShadowTrade(symbol=symbol,side="BUY",entry=snap["price"],quantity=1.0,status="OPEN",opened_at=now,reason=reason))

def adaptive_score(db):
    closed = list(db.scalars(select(ShadowTrade).where(ShadowTrade.status=="CLOSED")))
    if len(closed) < 5:
        return 0.0
    wins = sum(1 for t in closed if (t.pnl or 0) > 0)
    win_rate = wins / len(closed)
    avg = sum((t.pnl or 0) / max(t.entry * t.quantity, 1) for t in closed) / len(closed)
    # Conservative gate: require both positive sample expectancy and >=50% win rate.
    return max(-1.0, min(1.0, (win_rate - 0.5) + avg * 5))

def process_cycle():
    if not worker_lock.acquire(blocking=False):
        return
    try:
        now = now_utc()
        with Session() as db:
            if get_setting(db, "starting_cash") is None:
                put_setting(db, "starting_cash", STARTING_CASH)
                db.commit()
            # Apply a changed experiment budget only before any simulated
            # portfolio order exists; never rewrite the economics of past trades.
            if db.scalar(select(PaperTrade.id).limit(1)) is None:
                put_setting(db, "starting_cash", STARTING_CASH)
                if get_setting(db, "cash") is not None:
                    put_setting(db, "cash", STARTING_CASH)
                db.commit()
            snaps = []
            for symbol, exchange in WATCHLIST:
                snap = market_snapshot(symbol)
                if not snap:
                    continue
                snaps.append(snap)
                db.add(Quote(symbol=symbol,exchange=exchange,price=snap["price"],captured_at=now))
                update_shadow(db, snap, now)
            if not snaps:
                put_setting(db,"last_cycle",now.isoformat())
                put_setting(db,"last_quotes",0)
                db.commit()
                log.warning("No market data received; observation clock has not started or advanced.")
                return
            if get_setting(db, "observation_started") is None:
                put_setting(db, "observation_started", now.isoformat())
            started = datetime.fromisoformat(get_setting(db,"observation_started")).astimezone(timezone.utc)
            observation_complete = now >= started + timedelta(days=OBSERVATION_DAYS)
            put_setting(db,"last_cycle",now.isoformat())
            put_setting(db,"last_quotes",len(snaps))
            put_setting(db,"observation_complete",str(observation_complete).lower())
            put_setting(db,"adaptive_score",adaptive_score(db))
            db.commit()
            if observation_complete:
                run_autonomous_paper_cycle(db, snaps, now)
                db.commit()
            log.info("Cycle complete: %s quotes; observation_complete=%s",len(snaps),observation_complete)
    except Exception:
        log.exception("Worker cycle failed")
    finally:
        worker_lock.release()

def run_autonomous_paper_cycle(db, snaps, now):
    cash = float(get_setting(db,"cash",STARTING_CASH))
    score = adaptive_score(db)
    if score <= 0:
        put_setting(db,"cash",cash)
        return
    prices = {s["symbol"]:s for s in snaps}
    positions = list(db.scalars(select(Position).where(Position.quantity > 0)))
    # Exits: strategy reversal, 5% stop, or 10% target.
    for pos in positions:
        snap = prices.get(pos.symbol)
        if not snap: continue
        action, reason = signal_for(snap)
        if snap["price"] <= pos.avg_price*0.95 or snap["price"] >= pos.avg_price*1.10 or action=="EXIT":
            qty=pos.quantity; value=qty*snap["price"]; pnl=qty*(snap["price"]-pos.avg_price)
            cash += value; pos.quantity=0; pos.avg_price=0
            db.add(PaperTrade(symbol=pos.symbol,side="SELL",price=snap["price"],quantity=qty,value=value,pnl=pnl,executed_at=now,reason=reason))
    positions = list(db.scalars(select(Position).where(Position.quantity > 0)))
    held={p.symbol for p in positions}
    candidates=[s for s in snaps if s["symbol"] not in held and signal_for(s)[0]=="BUY"]
    candidates.sort(key=lambda s:(s["ret20"]+s["ret5"]),reverse=True)
    slots=max(0,MAX_POSITIONS-len(positions))
    # Fixed fractional budget and conservative cap; simulated orders only.
    budget=min(cash*RISK_PER_TRADE*5, cash/MAX_POSITIONS if MAX_POSITIONS else 0)
    for snap in candidates[:slots]:
        qty=int(budget//snap["price"])
        if qty <= 0: continue
        cost=qty*snap["price"]
        if cost > cash: continue
        pos=db.get(Position,snap["symbol"])
        if pos is None:
            pos=Position(symbol=snap["symbol"],quantity=0,avg_price=0); db.add(pos)
        pos.quantity=qty; pos.avg_price=snap["price"]; cash-=cost
        db.add(PaperTrade(symbol=snap["symbol"],side="BUY",price=snap["price"],quantity=qty,value=cost,pnl=0,executed_at=now,reason="Autonomous paper entry. "+signal_for(snap)[1]))
    put_setting(db,"cash",cash)

def worker_loop():
    while True:
        process_cycle()
        time.sleep(POLL_SECONDS)

@app.get("/")
def dashboard():
    return render_template("dashboard.html", observation_days=OBSERVATION_DAYS)

@app.get("/api/status")
def status():
    with Session() as db:
        started=get_setting(db,"observation_started")
        last=get_setting(db,"last_cycle")
        complete=get_setting(db,"observation_complete","false")=="true"
        cash=float(get_setting(db,"cash",STARTING_CASH))
        positions=list(db.scalars(select(Position).where(Position.quantity>0)))
        quotes=list(db.scalars(select(Quote).order_by(desc(Quote.captured_at)).limit(100)))
        latest={}
        for q in quotes:
            if q.symbol not in latest: latest[q.symbol]={"symbol":q.symbol,"exchange":q.exchange,"price":q.price,"time":q.captured_at.isoformat() if q.captured_at else None}
        market_value=sum(p.quantity*latest.get(p.symbol,{}).get("price",p.avg_price) for p in positions)
        realized=sum(t.pnl or 0 for t in db.scalars(select(PaperTrade).where(PaperTrade.side=="SELL")))
        unrealized=sum(p.quantity*(latest.get(p.symbol,{}).get("price",p.avg_price)-p.avg_price) for p in positions)
        shadow=list(db.scalars(select(ShadowTrade).order_by(desc(ShadowTrade.id)).limit(30)))
        trades=list(db.scalars(select(PaperTrade).order_by(desc(PaperTrade.id)).limit(30)))
        started_dt=datetime.fromisoformat(started).astimezone(timezone.utc) if started else None
        elapsed=max(0,(now_utc()-started_dt).total_seconds()/86400) if started_dt else 0
        return jsonify({"started":started,"last_cycle":last,"observation_complete":complete,"days_observed":round(elapsed,2),"days_required":OBSERVATION_DAYS,"cash":cash,"market_value":market_value,"equity":cash+market_value,"realized_pnl":realized,"unrealized_pnl":unrealized,"positions":[{"symbol":p.symbol,"quantity":p.quantity,"avg_price":p.avg_price,"last_price":latest.get(p.symbol,{}).get("price",p.avg_price)} for p in positions],"quotes":list(latest.values()),"shadow_trades":[{"symbol":t.symbol,"status":t.status,"entry":t.entry,"exit":t.exit,"pnl":t.pnl} for t in shadow],"paper_trades":[{"symbol":t.symbol,"side":t.side,"price":t.price,"quantity":t.quantity,"pnl":t.pnl,"time":t.executed_at.isoformat() if t.executed_at else None,"reason":t.reason} for t in trades],"adaptive_score":float(get_setting(db,"adaptive_score",0)),"last_quote_count":int(get_setting(db,"last_quotes",0))})

@app.post("/api/run-cycle")
def run_cycle():
    # Manual cycle trigger for testing; still simulated and never sends broker orders.
    process_cycle()
    return jsonify({"ok":True,"message":"Market analysis cycle requested."})

@app.post("/api/reset")
def reset():
    # Reset is deliberately local/private and should only be used before starting a fresh experiment.
    with Session() as db:
        for model in (Quote,ShadowTrade,PaperTrade,Position,Setting):
            db.query(model).delete()
        db.commit()
    process_cycle()
    return jsonify({"ok":True,"message":"Experiment reset. The 28-day observation clock starts with the next successful cycle."})

def start_worker_once():
    global worker_started
    if os.getenv("RUN_WORKER","true").lower()=="true" and not worker_started:
        worker_started = True
        threading.Thread(target=worker_loop,daemon=True,name="paper-trader-worker").start()

# Start under both `python app.py` and production WSGI (Gunicorn) imports.
start_worker_once()

if __name__ == "__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT","5000")))
