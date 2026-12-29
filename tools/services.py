"""Service-specific filters. Network input is never executed."""
import ipaddress
import json
import re
import subprocess

services = {"Google":"google", "Twitter":"twitter", "Download-GitHub":"github",
            "Dropbox":"dropbox", "LINE":"line"}
base = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/classical/"
tlds = set("android chrome dclk gbiz gle gmail goog google guge hangout nexus xn--flw351e xn--qcka1pmc youtube".split())
shared = set(("amazonaws.com s3.amazonaws.com cloudfront.net azure.com azureedge.net "
              "azurewebsites.net windows.net core.windows.net blob.core.windows.net fastly.net "
              "cloudflare.com cloudflare.net akamaized.net zendesk.com sentry.io microsoft.com "
              "vercel.app jsdelivr.net netlify.app workers.dev apple.com icloud.com "
              "npmjs.org npmjs.com npm.community co.uk co.jp com.cn").split())

def raw(url):
    return subprocess.check_output(["curl","-q","-fsS","--retry","2","--max-time","18",
        "--retry-max-time","30","--max-filesize","3000000",url],timeout=55).decode("utf-8-sig")

def network_rows(name, manual):
    if name == "Google":
        def google(file):
            data = json.loads(raw("https://www.gstatic.com/ipranges/"+file+".json"))
            return [ipaddress.ip_network(x["ipv4Prefix"]) for x in data["prefixes"] if "ipv4Prefix" in x]
        services4, cloud = google("goog"), google("cloud")
        if len(services4)<50 or len(cloud)<50:
            raise ValueError("Missing Google network data")
        for row in manual:
            if row.startswith("IP-CIDR,"):
                n=ipaddress.ip_network(row.split(",")[1])
                if not any(n.subnet_of(p) for p in services4) or any(n.overlaps(p) for p in cloud):
                    raise ValueError("Google ownership changed: "+str(n))
    if name != "Download-GitHub":
        return []
    meta=json.loads(raw("https://api.github.com/meta"))
    # Only public client endpoints. No Actions runners, hooks or cloud-wide ranges.
    nets = {ipaddress.ip_network(item) for key in ("web","api","git","pages","packages")
            for item in meta[key] if ":" not in item}
    if len(nets)<30 or any(n.prefixlen<20 or not n.is_global for n in nets):
        raise ValueError("Review GitHub network inventory")
    data=["IP-CIDR,"+str(n)+",no-resolve" for n in ipaddress.collapse_addresses(nets)]
    for d in meta["domains"]["packages"]:
        if re.fullmatch(r"[a-z0-9-]+registryv2prod\.blob\.core\.windows\.net",d):
            data.append("DOMAIN,"+d)
    return sorted(data)

def supplemental(name, manual, previous):
    if name not in services:
        return []
    rows=[]
    for line in raw(base+services[name]+".list").splitlines():
        line=line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("DOMAIN-REGEX,"):
            # Google media servers are covered by their parent domains.
            if name=="Download-GitHub" and line==r"DOMAIN-REGEX,^productionresultssa\d+\.blob\.core\.windows\.net$":
                rows.extend(f"DOMAIN,productionresultssa{i}.blob.core.windows.net" for i in range(20))
            elif name!="Google" or not line.endswith((r"\.googlevideo\.com$",r"\.xn--ngstr-lra8j\.com$")):
                raise ValueError("Unsupported regex in "+name)
            continue
        kind,host=line.lower().split(",")
        if kind not in ("domain","domain-suffix"):
            raise ValueError("Unexpected service rule")
        if host in shared or any(host==s or host.endswith("."+s) for s in ("binance.com","binance.info","okx.com","coinbase.com","kraken.com")):
            continue
        if name=="Download-GitHub" and "copilot" in host:
            continue
        if host in previous:
            continue
        rows.append(kind.upper()+","+host)
    if len(rows)<10:
        raise ValueError("Truncated service data in "+name)
    return rows + network_rows(name,manual)
