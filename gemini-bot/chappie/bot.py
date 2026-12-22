import json, logging, re, time
from .config import get_config
from .api import Discord
from .provider import answer

def run(name):
    c=get_config(name); (c["root"]/"state").mkdir(exist_ok=True); (c["root"]/"logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
      handlers=[logging.FileHandler(c["root"]/"logs"/(name+".log"),encoding="utf-8"),logging.StreamHandler()],force=True)
    if not c["token"] or not c["bot_id"] or not c["channels"]: raise SystemExit("Fill this bot's Discord token/ID and DISCORD_CHANNEL_IDS in .env")
    if name=="chappie" and (not c["openai_key"] or not c["openai_model"]): raise SystemExit("Set OPENAI_API_KEY and OPENAI_MODEL in .env")
    if name=="gemini" and not c["gemini_key"]: raise SystemExit("Set GEMINI_API_KEY in .env")
    statefile=c["root"]/"state"/(name+"_state.json")
    state=json.loads(statefile.read_text(encoding="utf-8")) if statefile.exists() else {"last":{},"own":[]}
    api=Discord(c["token"]); dbfile=c["root"]/"state"/(name+"_history.json")
    history=json.loads(dbfile.read_text(encoding="utf-8")) if dbfile.exists() else {}
    if not state["last"]:
        for ch in c["channels"]:
            m=api.messages(ch,1)
            if m: state["last"][ch]=str(m[0]["id"])
        statefile.write_text(json.dumps(state),encoding="utf-8")
        logging.info("Initial cursor saved; old messages will be ignored.")
    own=set(state["own"])
    logging.info("%s running; polling every %ss",name,c["interval"])
    while True:
        try:
            for ch in c["channels"]:
                msgs=list(reversed(api.messages(ch,100)))
                for m in msgs:
                    mid=str(m["id"])
                    if ch in state["last"] and int(mid)<=int(state["last"][ch]): continue
                    state["last"][ch]=mid
                    author=m.get("author",{}); uid=str(author.get("id",""))
                    if uid==c["bot_id"]: continue
                    content=m.get("content","")
                    ref=str((m.get("message_reference") or {}).get("message_id",""))
                    mentioned=c["bot_id"] in {str(x["id"]) for x in m.get("mentions",[])} or f"<@{c['bot_id']}>" in content or f"<@!{c['bot_id']}>" in content
                    if not (mentioned or ref in own or ch in c.get("free_channels",set())): continue
                    if author.get("bot") and uid not in c["bots"]: continue
                    if not author.get("bot") and c["users"] and uid not in c["users"]: continue
                    prompt=re.sub(rf"<@!?{re.escape(c['bot_id'])}>","",content).strip() or "こんにちは。"
                    key=ch
                    hist=history.get(key,[])[-c["history_limit"]:]
                    try:
                        reply=answer(c,hist,prompt).strip() or "回答を取得できませんでした。"
                        sent=api.send(ch,reply,mid); own.add(str(sent["id"]))
                        history.setdefault(key,[]).extend([{"role":"user","text":prompt},{"role":"assistant","text":reply}])
                        history[key]=history[key][-max(30,c["history_limit"]*3):]
                        state["own"]=list(own)[-500:]
                        dbfile.write_text(json.dumps(history,ensure_ascii=False),encoding="utf-8")
                        logging.info("Replied to %s",mid)
                    except Exception as e:
                        logging.exception("Reply failed")
                        try: api.send(ch,"応答中にエラーが発生しました。ログを確認してください。",mid)
                        except Exception: pass
                    statefile.write_text(json.dumps(state,ensure_ascii=False),encoding="utf-8")
            time.sleep(c["interval"])
        except KeyboardInterrupt:
            logging.info("Stopping."); break
        except Exception:
            logging.exception("Polling error; retrying in 30 seconds.")
            time.sleep(30)
