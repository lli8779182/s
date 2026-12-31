import json

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


class Spider(BaseSpider):
    def getName(self):
        return "91热爆"

    def init(self, extend=""):
        self.extend = extend or ""
        self.site = "https://rb.jnyk08.icu"
        self.api = "https://api.vuecloudrb.com"
        self.err = ""
        if isinstance(extend, str) and extend.strip().startswith("{"):
            try:
                obj = json.loads(extend.strip())
                if isinstance(obj, dict):
                    self.site = str(obj.get("site") or self.site).rstrip("/")
                    self.api = str(obj.get("api") or self.api).rstrip("/")
            except Exception as e:
                self.err = "ext解析失败:%s" % e

    def isVideoFormat(self, url):
        return True

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _fetch_json(self, path, params=None):
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Referer": self.site + "/",
            "Origin": self.site,
        }
        # 优先 requests，不可用则退回 urllib
        try:
            import requests
            r = requests.get(self.api + path, headers=headers, params=params or {}, timeout=6, verify=False)
            if r.status_code != 200:
                self.err = "HTTP %s" % r.status_code
                return {}
            return r.json()
        except Exception as e_req:
            try:
                import ssl
                from urllib.parse import urlencode
                from urllib.request import Request, urlopen
                q = urlencode(params or {})
                url = self.api + path + (("?" + q) if q else "")
                ctx = ssl._create_unverified_context()
                req = Request(url, headers=headers)
                with urlopen(req, timeout=6, context=ctx) as resp:
                    code = getattr(resp, "status", 200)
                    if code != 200:
                        self.err = "HTTP %s" % code
                        return {}
                    return json.loads(resp.read().decode("utf-8", errors="ignore"))
            except Exception as e_url:
                self.err = "%s | %s" % (str(e_req)[:40], str(e_url)[:40])
                return {}

    def _fallback_list(self, tag):
        return [{
            "vod_id": "diag_1",
            "vod_name": "[%s] %s" % (tag, self.err or "无数据返回"),
            "vod_pic": "https://via.placeholder.com/300x400.png?text=91RB",
            "vod_remarks": "检查网络/源",
        }]

    def homeContent(self, filter):
        cls = [
            {"type_id": "all", "type_name": "推荐"},
            {"type_id": "new", "type_name": "最新"},
            {"type_id": "hot", "type_name": "热门"},
        ]
        items = self.homeVideoContent().get("list", [])
        return {"class": cls, "list": items}

    def homeVideoContent(self):
        if not hasattr(self, "api"):
            self.init("")
        raw = self._fetch_json("/videos/index_byall", {"page": 1, "size": 24, "categories": 0, "sort": "post_date"})
        content = raw.get("content") if isinstance(raw, dict) else {}
        data = (content or {}).get("list_new") if isinstance(content, dict) else {}
        rows = data.get("data") if isinstance(data, dict) else []
        out = []
        for i in (rows or []):
            if isinstance(i, dict) and (i.get("video_id") or i.get("id")):
                vid = str(i.get("video_id") or i.get("id"))
                out.append({
                    "vod_id": vid,
                    "vod_name": str(i.get("title") or i.get("name") or vid),
                    "vod_pic": str(i.get("video_img") or i.get("screenshot1") or ""),
                    "vod_remarks": str(i.get("duration") or ""),
                })
        return {"list": out or self._fallback_list("首页")}

    def categoryContent(self, tid, pg, filter, extend):
        if not hasattr(self, "api"):
            self.init(extend)
        pg = int(pg or 1)
        raw = self._fetch_json("/videos/index", {"page": pg, "size": 24})
        content = raw.get("content") if isinstance(raw, dict) else {}
        rows = content.get("data") if isinstance(content, dict) else []
        out = []
        for i in (rows or []):
            if isinstance(i, dict) and (i.get("video_id") or i.get("id")):
                vid = str(i.get("video_id") or i.get("id"))
                out.append({
                    "vod_id": vid,
                    "vod_name": str(i.get("title") or i.get("name") or vid),
                    "vod_pic": str(i.get("video_img") or i.get("screenshot1") or ""),
                    "vod_remarks": str(i.get("duration") or ""),
                })
        return {"list": out or self._fallback_list("分类"), "page": pg, "pagecount": pg, "limit": 24, "total": len(out)}

    def detailContent(self, ids):
        vid = str(ids[0])
        return {"list": [{
            "vod_id": vid,
            "vod_name": vid,
            "vod_content": self.err or "详情占位",
            "vod_play_from": "直连",
            "vod_play_url": "播放$" + vid,
        }]}

    def searchContent(self, key, quick, pg="1"):
        return {"list": []}

    def searchContentPage(self, key, quick, pg):
        return {"list": []}

    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "playUrl": "", "url": str(id), "header": {"User-Agent": "Mozilla/5.0"}}

    def localProxy(self, param):
        return None
