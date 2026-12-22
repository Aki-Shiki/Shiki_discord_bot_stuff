import requests
BASE="https://discord.com/api/v10"
class Discord:
    def __init__(self, token):
        self.s=requests.Session()
        self.s.headers.update({"Authorization":"Bot "+token,"Content-Type":"application/json"})
    def messages(self, channel, limit=100):
        r=self.s.get(f"{BASE}/channels/{channel}/messages",params={"limit":limit},timeout=30)
        r.raise_for_status(); return r.json()
    def send(self, channel, text, reply):
        r=self.s.post(f"{BASE}/channels/{channel}/messages",
          json={"content":text[:1900],"message_reference":{"message_id":str(reply),"channel_id":str(channel)},
                "allowed_mentions":{"replied_user":False}},timeout=30)
        r.raise_for_status(); return r.json()
