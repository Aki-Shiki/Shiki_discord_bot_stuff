import requests
def answer(cfg, history, prompt):
    if cfg["name"]=="chappie":
        if not cfg["openai_key"] or not cfg["openai_model"]:
            raise RuntimeError("Set OPENAI_API_KEY and OPENAI_MODEL in .env")
        inp=[]
        for h in history:
            inp.append({"role":h["role"],"content":[{"type":"input_text" if h["role"]=="user" else "output_text","text":h["text"]}]})
        inp.append({"role":"user","content":[{"type":"input_text","text":prompt}]})
        r=requests.post("https://api.openai.com/v1/responses",
          headers={"Authorization":"Bearer "+cfg["openai_key"]},
          json={"model":cfg["openai_model"],"instructions":cfg["system"],"input":inp,"max_output_tokens":900},timeout=90)
        if not r.ok: raise RuntimeError(f"OpenAI {r.status_code}: {r.text[:500]}")
        return "\n".join(c.get("text","") for o in r.json().get("output",[]) for c in o.get("content",[]) if c.get("type")=="output_text")
    if not cfg["gemini_key"]: raise RuntimeError("Set GEMINI_API_KEY in .env")
    contents=[{"role":"user" if h["role"]=="user" else "model","parts":[{"text":h["text"]}]} for h in history]
    contents.append({"role":"user","parts":[{"text":prompt}]})
    url=f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['gemini_model']}:generateContent"
    r=requests.post(url,headers={"x-goog-api-key":cfg["gemini_key"]},
      json={"systemInstruction":{"parts":[{"text":cfg["system"]}]},"contents":contents,
            "generationConfig":{"maxOutputTokens":900}},timeout=90)
    if not r.ok: raise RuntimeError(f"Gemini {r.status_code}: {r.text[:500]}")
    c=r.json().get("candidates",[])
    return "".join(x.get("text","") for x in c[0].get("content",{}).get("parts",[])) if c else "Gemini returned no response."
