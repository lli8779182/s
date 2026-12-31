import sys
import json
import time
import ssl
from urllib.parse import urlencode

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    urllib3 = None

try:
    import requests
except Exception:
    requests = None

try:
    from urllib.request import Request, urlopen
except Exception:
    Request = urlopen = None

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


class Spider(BaseSpider):
    sites = [
        "https://rb.jnyk08.icu",
        "https://91rb.com",
    ]
    api = "https://api.vuecloudrb.com"
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

    def getName(self):
        return "91热爆"

    def init(self, extend=""):
        self.site = self.sites[0]
        self.last_error = ""
        self._site_cooldown = {}
        self._global_530_until = 0.0
        if extend:
            ext = str(extend).strip()
            if ext.startswith("http"):
                self.site = ext.rstrip("/")
            elif ext.startswith("{"):
                try:
                    obj = json.loads(ext)
                    if isinstance(obj, dict):
                        if obj.get("site"):
                            self.site = str(obj["site"]).rstrip("/")
                        if obj.get("api"):
                            self.api = str(obj["api"]).rstrip("/")
                except Exception:
                    pass
        self.headers = self._make_headers(self.site)

    def _make_headers(self, site):
        return {
            "User-Agent": self.ua,
            "Accept": "application/json, text/plain, */*",
            "Referer": site + "/",
            "Origin": site,
        }

    def isVideoFormat(self, url):
        return True

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _ok(self):
        if not hasattr(self, "site") or not hasattr(self, "headers"):
            self.init("")

    def _http_get_json(self, url, params, headers):
        if requests is not None:
            r = requests.get(url, headers=headers, params=params, timeout=6, verify=False)
            if r.status_code == 530:
                raise RuntimeError("HTTP 530 (网关/节点拦截)")
            if r.status_code != 200:
                raise RuntimeError("HTTP %s"
