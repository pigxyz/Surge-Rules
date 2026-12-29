"""Offline checks for generated Surge service rules, independent of the active profile."""
from pathlib import Path
from ipaddress import ip_address,ip_network
import re
from services import services,shared

folder = Path(__file__).resolve().parents[1]/"lists"
def load(name):
    result=[]
    for line in (folder/(name+".list")).read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        kind,host,*opts=line.split(",")
        if kind=="IP-CIDR":
            assert opts==["no-resolve"]
            result.append((kind,ip_network(host)))
        else:
            assert kind in ("DOMAIN-SUFFIX","DOMAIN") and not opts
            if name in services:
                assert host not in shared
            result.append((kind,host))
    return result

def match(rules,h):
    addr=ip_address(h) if re.fullmatch(r"[0-9.]+",h) else None
    for kind,v in rules:
        if kind=="IP-CIDR":
            if addr and addr in v:
                return True
        elif h==v or (kind=="DOMAIN-SUFFIX" and h.endswith("."+v)):
            return True
    return False

def check():
    all_groups={n:load(n) for n in ("Binance","Download","AI","Download-GitHub","Google","Twitter","Dropbox","LINE")}
    def first(h):
        return next((k for k,v in all_groups.items() if match(v,h)),None)
    cases={
        "Binance":"www.binance.com api.binance.com",
        "Download":"www.npmjs.com dl.google.com update.googleapis.com",
        "AI":"gemini.google.com api.githubcopilot.com copilot-proxy.githubusercontent.com copilot-telemetry-service.githubusercontent.com grok.com",
        "Google":"accounts.google.com mail.google.com www.gstatic.com 142.250.1.2",
        "Twitter":"x.com api.x.com t.co pbs.twimg.com 104.244.42.2",
        "LINE":"line.me line.biz cdn.line-scdn.net 147.92.128.2",
        "Dropbox":"dropbox.com www.dropbox.com content.dropboxapi.com 162.125.3.1",
        "Download-GitHub":"api.github.com github.career raw.githubusercontent.com ghcr.io github-cloud.s3.amazonaws.com",
        None:"www.example.net 8.8.8.8 8.8.4.4 1.1.1.1 192.168.1.1 other.blob.core.windows.net other.amazonaws.com foo.zendesk.com github.com.example.net nottwitter.com githubassets.com.test",
    }
    for k,v in cases.items():
        for h in v.split():
            assert first(h)==k,(h,k,first(h))
    for k in services:
        for t,h in all_groups[k]:
            samples=[str(h[0]),str(h[-1])] if t=="IP-CIDR" else [h]
            for s in samples:
                assert first(s)==k,(s,k,first(s))
    print("Service rules and network boundaries verified")

if __name__=="__main__":
    check()
