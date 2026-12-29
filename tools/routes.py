"""Constrained imports for the service lists. Inputs are data, never executable code."""
from concurrent.futures import ThreadPoolExecutor
from ipaddress import ip_network, collapse_addresses
import json
import re
from services import raw, base, shared

names="SteamCN Steam TruthSocial Migu DouYin XiaoHongShu CCTV Telegram BiliBili LinkedIn Instagram Facebook Threads Whatsapp YouTube Apple_All_No_Resolve".split()
core={"Binance","AI","Crypto"}
voice="https://openai.com/chatgpt-voice.json"
telegram="https://core.telegram.org/resources/cidr.txt"
fb="https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/facebook.list"
root_hosts=set("amazonaws.com s3.amazonaws.com github.com github.io tencent.com cloudfront.net aliyuncs.com azure.com livekit.cloud datadoghq.com sentry.io intercom.io stripe.com cloudflare.com googledrive.com google.com googleapis.com gstatic.com ggpht.com githubusercontent.com shortlink.me netlify.app akamai.net akamaized.net fastly.net qcloud.com azureedge.net".split())
extra_skip=set("http-intake.logs.us5.datadoghq.com browser-intake-datadoghq.com host.livekit.cloud turn.livekit.cloud chatbotclaude.com crixet.com cdn.usefathom.com appsflayer.com shortconn.im.qcloud.com appsflyer.com".split())
def import_all(sources):
    urls=sorted({u for n in names+sorted(core) for u in sources[n]})
    for u in urls:
        if u not in {voice,telegram,fb} and not (u.startswith(base) and re.fullmatch(r"[a-z0-9@!_-]+\.list",u[len(base):])):
            raise ValueError("Unapproved service feed")
    with ThreadPoolExecutor(5) as ex:
        return dict(zip(urls,ex.map(raw,urls)))

def allowed(n,h):
    if h in root_hosts or h in extra_skip or h in shared-{"apple.com","icloud.com"}:
        return False
    if n=="TruthSocial":return h in {"truthsocial.com","truthsocialmedia.com","truthplus.com"}
    if n=="Migu":return h in {"migu.cn","miguvideo.com","cmvideo.cn","migucloud.com","migufun.com","migufm.com","migutv.com"}
    if n=="Facebook":return bool(re.fullmatch(r"(?:[a-z0-9.-]+\.)?(?:fb|fbcdn|facebook|facebookmail|messenger|fbwat|fbwatch|fbcdn-photos|fbsbx|meta|tfbnw|m)\.(?:com|net|me|watch|gg|ch|org|co|tv|io)",h))
    if n=="Instagram":return h in {"instagram.com","instagr.am","cdninstagram.com","ig.me","igcdn.com","igsonar.com","igtv.com","instagram-engineering.com","instagrampartners.com","instagram-press.com"} or h.endswith(".instagram.com")
    if n=="Whatsapp":return h in {"whatsapp.com","whatsapp.net","whatsapp.org","whatsapp.cc","wa.me","whatsappbrand.com","whatsapp.biz","whatsapp.tv"}
    if n=="Apple_All_No_Resolve":
        return bool(re.match(r"^(?:apple|icloud|itunes|appstore|applemusic|applepay|applecare|mac|me)\.(?:com|net|org|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2})$",h)) or h.endswith((".apple.com",".icloud.com",".apple-dns.net",".cdn-apple.com",".apple-mapkit.com",".mzstatic.com",".itunes.com",".apple.com.akadns.net","-apple.com.akadns.net")) or h in {"apple.com.akadns.net","apple-cloudkit.com","axm-usercontent-apple.com","apple-events.akamaized.net","apple-dns.net","apple.news","apple.co","icloud-content.com","cdn-apple.com","apple-mapkit.com","appsto.re","applepay.com","aaplimg.com","apple.com.edgekey.net","notary-submissions-prod.s3-accelerate.amazonaws.com","notary-submissions-prod.s3.us-west-2.amazonaws.com"}
    return True

def domain_ok(h):
    return len(h)<=253 and (h=="youtube" or re.fullmatch(r"(?:[a-z0-9_][a-z0-9_-]{0,62}\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]+)",h))

def collect(n,urls,contents):
    out=[]
    for u in urls:
        content=contents[u]
        if u in (voice,telegram,fb):
            v=[d['ipv4Prefix'] for d in json.loads(content)['prefixes'] if 'ipv4Prefix' in d] if u==voice else [s.strip() for s in content.splitlines() if s.strip() and ':' not in s and not s.startswith('#')]
            nets=set(map(ip_network,v))
            if len(nets)<(100 if u==voice else 5) or any(a.version!=4 or not a.is_global or a.prefixlen<(32 if u==voice else 14) for a in nets):
                raise ValueError("Check public IP feed for "+n)
            out.extend("IP-CIDR,"+str(a)+",no-resolve" for a in sorted(nets))
            continue
        start=len(out)
        for row in content.splitlines():
            if not row or row.startswith('#'):continue
            k,_,h=row.partition(',')
            h=h.lower()
            if k=="DOMAIN-REGEX" and n=="AI" and h.startswith("^chatgpt-async-webps-prod-"):continue
            if k not in ("DOMAIN","DOMAIN-SUFFIX"):
                if n in ("Migu","TruthSocial"):continue
                raise ValueError("Invalid type "+n)
            if allowed(n,h):
                if not domain_ok(h):raise ValueError("Invalid service domain "+h)
                out.append(k+","+h)
        if len(out)==start:raise ValueError("No usable records for "+u)
    return out

def merge(n,src):
    dom={}
    ips=[]
    rest=[]
    for row in src:
        kind,h,*opts=row.split(',')
        if kind in ('DOMAIN','DOMAIN-SUFFIX'):
            if not domain_ok(h) or opts:raise ValueError(row)
            if kind=='DOMAIN-SUFFIX' or h not in dom:dom[h]=kind
        elif kind=='IP-CIDR':
            net=ip_network(h)
            if net.version!=4 or not net.is_global or opts!=['no-resolve'] or (net.prefixlen<14 and h!='17.0.0.0/8'):raise ValueError(row)
            ips.append(net)
        elif kind in ('IP-ASN','PROCESS-NAME','USER-AGENT'):
            if not re.fullmatch(r'[a-zA-Z0-9._*%?-]+',h) or opts!=(['no-resolve'] if kind=='IP-ASN' else []):raise ValueError(row)
            rest.append(row)
        else:raise ValueError(row)
    # A suffix already covers its children in the same policy.
    rows=[]
    for h,k in sorted(dom.items()):
        if not any(dom.get(h[i+1:])=='DOMAIN-SUFFIX' for i,c in enumerate(h) if c=='.'):
            rows.append(k+','+h)
    rows+=['IP-CIDR,'+str(a)+',no-resolve' for a in collapse_addresses(ips)]
    return rows+list(dict.fromkeys(rest))

def guard(n,new,old):
    a,b=set(old),set(new)
    if not b or len(a-b)>max(3,len(a)//5) or len(b-a)>max(12,len(a)//3):
        raise ValueError("Review upstream change in "+n)

def verify(lists):
    def hit(n,h):
        for row in lists[n]:
            k,v=row.split(',')[:2]
            if k=='DOMAIN' and v==h:return True
            if k=='DOMAIN-SUFFIX' and (v==h or h.endswith('.'+v)):return True
        return False
    # Dedicated owner coverage, independent of client-side policy names.
    cases={"SteamCN":"steamchina.com","Steam":"steamcommunity.com","TruthSocial":"truthsocial.com",
           "Migu":"www.migu.cn","DouYin":"douyin.com","XiaoHongShu":"xhslink.com",
           "CCTV":"cctv.com","Telegram":"t.me web.telegram.org","BiliBili":"www.bilibili.com",
           "LinkedIn":"www.linkedin.com login.linkedin.com jobs.linkedin.com www.linkedin.cn lnkd.in static.licdn.com linkedin.at",
           "Instagram":"instagram.com cdninstagram.com","Threads":"threads.com threads.net",
           "Whatsapp":"whatsapp.net wa.me","Facebook":"fbcdn.net facebook.com messenger.com",
           "Apple_All_No_Resolve":"apps.apple.com itunes.apple.com","YouTube":"www.youtube.com googlevideo.com",
           "Crypto":"okx.com okx-dns.com api.coinbase.com api.kraken.com bybit.com",
           "Binance":"www.binance.com api.binance.com","WiFi-Calling":"epdg.epc.mnc260.mcc310.pub.3gppnetwork.org",
           "Finance-US":"chase.com","Finance-HK":"hsbc.com.hk alipay.hk wechatpay.com.hk bankcomm.com.mo",
           "FinTech":"wise.com paypal.com","Broker":"ibkr.com futuhk.com longbridge.hk",
           "AI":"chatgpt.com claude.ai gemini.google.com"}
    for n,items in cases.items():
        for h in items.split():
            if not hit(n,h):raise ValueError("Missing required entry in "+n+": "+h)
    critical=("Binance","Crypto","Finance-US","Finance-HK","FinTech","Broker","WiFi-Calling","LinkedIn")
    for n in critical:
        for row in lists[n]:
            if row.startswith(("DOMAIN,","DOMAIN-SUFFIX,")):
                h=row.split(',')[1]
                if any(hit(o,h) for o in critical if o!=n):raise ValueError("Cross-group host: "+h)
    if hit('Finance-HK','bankcomm.com.tw'):raise ValueError('Unexpected regional bank')
    for n in names:
        for row in lists[n]:
            if row.startswith("IP-CIDR,") and not row.endswith(",no-resolve"):raise ValueError("Resolution flag missing")
            if (n,row)!=("YouTube","DOMAIN-SUFFIX,ggpht.com") and row.startswith("DOMAIN-SUFFIX,") and row.split(',')[1] in root_hosts:raise ValueError("Shared service "+row)
    if any(r.startswith("IP-CIDR,") for r in lists["Whatsapp"]):raise ValueError("Avoid shared hosting ranges")
