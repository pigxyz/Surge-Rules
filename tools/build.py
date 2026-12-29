"""Build Surge RULE-SET files. All inputs are public service rules."""
from pathlib import Path
import routes
from services import services, supplemental, tlds, base
import argparse, ipaddress, json, re, subprocess

root = Path(__file__).resolve().parents[1]
out = root / "lists"
categories = "AI Finance-US Finance-HK FinTech Broker Binance Crypto Download Download-GitHub Download-Regional WiFi-Calling Direct-CN Google Twitter Dropbox LINE".split()
sources = json.loads((root / "sources.json").read_text())
# Avoid shared endpoints, broad keywords and cross-category conflicts.
skip = {"Broker": {"schwabbank.com", "shortconn.im.qcloud.com", "shortconnv6.im.qcloud.com",
                   "loginv6.im.qcloud.com", "cg.play-analytics.com"},
        "AI": {"cdn.usefathom.com", "apis.google.com"},
        "Crypto": {"appsflayer.com"}}

def parse(raw, name, upstream=False):
    rows = []
    for item in raw.splitlines():
        item = item.split(" //")[0].strip()
        if not item or item.startswith(("#","//")):
            continue
        cols = [c.strip() for c in item.split(",")]
        kind, value = cols[:2]
        value = value.lower()
        if kind == "IP-CIDR":
            net = ipaddress.ip_network(value)
            if net.version != 4 or not net.is_global or net.prefixlen < (15 if name=="Google" and value in {"142.250.0.0/15","192.178.0.0/15"} else 16) or cols[2:] not in ([], ["no-resolve"]):
                raise ValueError("Review IP range in " + name)
            line = f"IP-CIDR,{net},no-resolve"
        elif upstream and name == "AI" and kind == "DOMAIN-KEYWORD" and value in ("colab","developerprofiles","generativelanguage"):
            continue
        elif kind in ("DOMAIN","DOMAIN-SUFFIX") and len(cols)==2:
            if name=="Google" and kind=="DOMAIN-SUFFIX" and (value in tlds or value=="xn--p8j9a0d9c9a.xn--q9jyb4c"):
                rows.append(kind+","+value)
                continue
            if not re.fullmatch(r"(?:[a-z0-9][a-z0-9_-]{0,62}\.)+[a-z]{2,63}",value) or value.endswith((".local",".internal",".lan",".invalid")):
                raise ValueError("Invalid hostname in " + name)
            if upstream and value in skip.get(name,set()):
                continue
            line = kind + "," + value
        else:
            raise ValueError("Unapproved rule type in " + name)
        rows.append(line)
    if not rows:
        raise ValueError("Empty input in " + name)
    return rows

def fetch(url):
    if not re.fullmatch(r"https://raw\.githubusercontent\.com/forecho/broker-rules/main/rule/Surge/([A-Za-z]+/)?[A-Za-z]+\.list",url):
        raise ValueError("Unexpected source URL")
    org, repo, ref, path = url.split("/", 3)[3].split("/", 3)
    api = f"https://api.github.com/repos/{org}/{repo}/contents/{path}?ref={ref}"
    for endpoint in (url, api):
        response = subprocess.run(["curl","-q","-fsS","--max-time","15","--retry","1",
            "--retry-max-time","20","--max-filesize","1000000",
            "-H","Accept: application/vnd.github.raw+json",endpoint],stdout=subprocess.PIPE)
        if not response.returncode and response.stdout.strip():
            return response.stdout.decode("utf-8-sig")
    raise RuntimeError("Both GitHub endpoints failed for " + path)

def build(refresh):
    if set(sources["Binance"]) & set(sources["Crypto"]):
        raise ValueError("Binance and Crypto must not share upstream lists")
    result = {}
    feeds=routes.import_all(sources) if refresh else {}
    for name in categories:
        manual = parse((root/"src"/(name+".list")).read_text(),name)
        file = out/(name+".list")
        if refresh:
            rules = manual.copy()
            if name in routes.core:
                existing={line.split(",")[1] for line in rules}
                for line in routes.collect(name,sources[name],feeds):
                    key=line.split(",")[1]
                    if key in existing:continue
                    rules.extend(parse(line,name,True))
                    existing.add(key)
            else:
                for url in sources.get(name,[]):
                    rules += parse(fetch(url),name,True)
            if name in services:
                used={row.split(",")[1] for earlier in result.values() for row in earlier}
                extra=supplemental(name,manual,used)
                rules+=parse("\n".join(extra),name,True)
            rules = list(dict.fromkeys(rules))
            if (name in sources or name in services) and file.exists():
                old = set(parse(file.read_text(),name))
                if len(old-set(rules))>max(3,len(old)//5) or len(set(rules)-old)>max(12,len(old)//3):
                    raise ValueError("Large upstream change, review " + name)
        else:
            rules = parse(file.read_text(),name)
        if len(set(rules))!=len(rules) or not set(manual)<=set(rules):
            raise ValueError("Duplicates or missing local entries in "+name)
        result[name]=rules
    seen=[]
    for group,lines in result.items():
        for row in lines:
            if row.startswith("IP-CIDR,"):
                net=ipaddress.ip_network(row.split(",")[1])
                if any(net.overlaps(n) and (group in services or g in services) for n,g in seen):
                    raise ValueError("Overlapping network: "+row)
                seen.append((net,group))
    owners={}
    for name, rules in result.items():
        for line in rules:
            value=line.split(",")[1]
            if value in owners and owners[value]!=name:
                raise ValueError("Cross-list conflict: "+value)
            owners[value]=name
    # A child override must precede a parent rule in another file.
    order = ["Binance", "Direct-CN", "Crypto", "Download", "AI", "Download-GitHub",
             "Finance-US", "Finance-HK", "FinTech", "Broker", "WiFi-Calling", "Download-Regional",
             "Google", "Twitter", "Dropbox", "LINE"]
    for name, rules in result.items():
        for line in rules:
            kind, value = line.split(",")[:2]
            if kind == "DOMAIN-SUFFIX":
                for host, child in owners.items():
                    if host.endswith("."+value) and order.index(child)>order.index(name):
                        raise ValueError("Shadowed host: "+host)
    expected={"paypal.com":"FinTech","capitalone.com":"Finance-US","schwabbank.com":"Finance-US",
              "schwab.com":"Broker","ibkr.com":"Broker","hsbc.com.hk":"Finance-HK","deepseek.com":"Direct-CN",
              "okx.com":"Crypto","claude.ai":"AI","chatgpt.com":"AI","muse.ai":"AI","gemini.google.com":"AI",
              "videos.openai.com":"Download","assets1.xboxlive.com":"Download-Regional","pub.3gppnetwork.org":"WiFi-Calling"}
    expected.update(dict.fromkeys("interactivebrokers.hk ibkr.com.hk".split(), "Broker"))
    expected.update(dict.fromkeys(("icbcasia.com antbank.hk antbank.mo bankcomm.com.mo "
                                   "alipay.hk wechatpay.com.hk").split(), "Finance-HK"))
    expected.update(dict.fromkeys("binance.com binance.info bnbchain.org appsflayer.com www.qa1fdg.net".split(), "Binance"))
    expected.update({"google.com":"Google","googleapis.com":"Google","x.com":"Twitter",
                     "twitter.com":"Twitter","github.com":"Download-GitHub","ghcr.io":"Download-GitHub",
                     "githubcopilot.com":"AI","dropbox.com":"Dropbox","line.me":"LINE"})
    for host,name in expected.items():
        if owners.get(host)!=name:
            raise ValueError("Missing mapping for "+host)
    for name in routes.names:
        manual=(root/"src"/(name+".list")).read_text().splitlines()
        pinned=[s for s in manual if s and not s.startswith("#")]
        f=out/(name+".list")
        known=[s for s in f.read_text().splitlines() if s and not s.startswith("#")] if f.exists() else []
        if refresh:
            data=routes.merge(name,pinned+routes.collect(name,sources[name],feeds))
            if known:routes.guard(name,data,known)
        else:
            data=routes.merge(name,known)
            if data!=known or routes.merge(name,pinned+known)!=known:raise ValueError("Missing or duplicate rules in "+name)
        result[name]=data
    routes.verify(result)
    order+=routes.names
    for name,rules in result.items():
        print(name,len(rules))
        if refresh:
            header = "# "+name+" | Generated by tools/build.py\n"
            if name in services:
                header+="# Adapted from "+base+services[name]+".list (see licenses/MetaCubeX.txt)\n"
                if name=="Download-GitHub":
                    header+="# GitHub public endpoints https://api.github.com/meta\n"
            for url in sources.get(name,[]):
                header+="# Adapted from "+url+" (see licenses/)\n"
            (out/(name+".list")).write_text(header+"\n".join(rules)+"\n")

    if refresh:
        rows = ["# 规则集目录", "", "按类别列出，匹配顺序请见仓库首页。币安单独订阅 Binance.list，其他交易所订阅 Crypto.list。香港银行按需启用，区域下载放在国内直连之后。", "",
                "| 规则集 | 规则数 |", "| --- | ---: |"]
        rows.extend(f"| [{name}.list]({name}.list) | {len(result[name])} |" for name in order)
        rows.append(f"| **合计** | **{sum(map(len, result.values()))}** |")
        (out/"README.md").write_text("\n".join(rows)+"\n")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--refresh",action="store_true")
    build(cli.parse_args().refresh)
    from check_services import check
    check()
