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
                raise RuntimeError("HTTP %s" % r.status_code)
            return r.json()
        if urlopen is not None:
            q = urlencode(params or {})
            full_url = url + (("?" + q) if q else "")
            ctx = ssl._create_unverified_context()
            req = Request(full_url, headers=headers)
            with urlopen(req, timeout=6, context=ctx) as resp:
                code = getattr(resp, "status", 200)
                if code == 530:
                    raise RuntimeError("HTTP 530 (网关/节点拦截)")
                if code != 200:
                    raise RuntimeError("HTTP %s" % code)
                raw = resp.read().decode("utf-8", errors="ignore")
                return json.loads(raw)
        raise RuntimeError("无可用HTTP库")

    def _get(self, path, params=None, allow_during_cooldown=False):
        self._ok()
        now = time.time()
        if not allow_during_cooldown and now < self._global_530_until:
            return {}

        errors = []
        candidates = [self.site] + [s for s in self.sites if s != self.site]
        saw_530 = False

        for s in candidates:
            cd_until = self._site_cooldown.get(s, 0.0)
            if now < cd_until and not allow_during_cooldown:
                errors.append("%s:冷却中" % s)
                continue
            try:
                hdrs = self._make_headers(s)
                data = self._http_get_json(self.api + path, params or {}, hdrs)
                if isinstance(data, dict) and data:
                    self.site = s
                    self.headers = hdrs
                    self.last_error = ""
                    self._global_530_until = 0.0
                    return data
                errors.append("%s:空响应" % s)
            except Exception as e:
                msg = str(e)
                if "530" in msg:
                    saw_530 = True
                    self._site_cooldown[s] = now + 25.0
                errors.append("%s:%s" % (s, msg[:60]))

        if saw_530:
            self._global_530_until = now + 15.0
        self.last_error = " | ".join(errors) if errors else "未知请求失败"
        return {}

    def _error_vod(self, title_prefix="接口异常"):
        return [{
            "vod_id": "err_0",
            "vod_name": "[%s] %s" % (title_prefix, (self.last_error or "无法连接 API")[:90]),
            "vod_pic": "",
            "vod_remarks": "换节点/改ext",
        }]

    def _time(self, s):
        try:
            s = int(s or 0)
            h, m, sec = s // 3600, s % 3600 // 60, s % 60
            return "%02d:%02d:%02d" % (h, m, sec) if h else "%02d:%02d" % (m, sec)
        except Exception:
            return ""

    def _pic(self, i):
        return i.get("video_img") or i.get("screenshot1") or i.get("img") or ""

    def _items(self, data):
        if isinstance(data, dict):
            data = (
                data.get("data")
                or (data.get("list_new") or {}).get("data")
                or (data.get("list_hot") or {}).get("data")
                or []
            )
        res = []
        for i in (data or []):
            if not isinstance(i, dict):
                continue
            vid = str(i.get("video_id") or i.get("id") or "")
            if not vid:
                continue
            res.append({
                "vod_id": vid,
                "vod_name": i.get("title") or i.get("name") or "",
                "vod_pic": self._pic(i),
                "vod_remarks": self._time(i.get("duration", 0)),
            })
        return res

    def homeContent(self, filter):
        cls = [
            {"type_id": "all", "type_name": "推荐"},
            {"type_id": "new", "type_name": "最新"},
            {"type_id": "hot", "type_name": "热门"},
        ]
        try:
            c = self._get("/videos/classification", {
                "page": 1, "size": 50, "categories": 0, "sort": "post_date"
            }).get("content", [])
            if isinstance(c, list):
                cls += [
                    {"type_id": str(i.get("category_id")), "type_name": i.get("title", "")}
                    for i in c if isinstance(i, dict) and i.get("category_id")
                ]
        except Exception:
            pass

        raw = self._get("/videos/index_byall", {
            "page": 1, "size": 24, "categories": 0, "sort": "post_date"
        }, allow_during_cooldown=True)
        content = raw.get("content", {}) if isinstance(raw, dict) else {}
        list_data = content.get("list_new", {}) if isinstance(content, dict) else {}
        items = self._items(list_data)
        if not items and self.last_error:
            items = self._error_vod("首页失败")
        return {"class": cls, "list": items}

    def homeVideoContent(self):
        raw = self._get("/videos/index_byall", {
            "page": 1, "size": 24, "categories": 0, "sort": "post_date"
        }, allow_during_cooldown=True)
        content = raw.get("content", {}) if isinstance(raw, dict) else {}
        list_data = content.get("list_new", {}) if isinstance(content, dict) else {}
        items = self._items(list_data)
        if not items and self.last_error:
            items = self._error_vod("推荐失败")
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        tid_str = str(tid)
        if tid_str == "all":
            content = self._get("/videos/index", {"page": pg, "size": 24}).get("content", {})
            data = content if isinstance(content, dict) else {}
        elif tid_str == "new":
            content = self._get("/videos/index_byall", {"page": pg, "size": 24, "categories": 0, "sort": "post_date"}).get("content", {})
            data = (content or {}).get("list_new", {}) if isinstance(content, dict) else {}
        elif tid_str == "hot":
            content = self._get("/videos/index_byall", {"page": pg, "size": 24, "categories": 0, "sort": "video_viewed"}).get("content", {})
            data = (content or {}).get("list_hot", {}) if isinstance(content, dict) else {}
        elif tid_str.startswith("tag_"):
            content = self._get("/videos/list_bytags", {"page": pg, "size": 24, "categories": 0, "sort": "post_date", "tags": tid_str[4:]}).get("content", {})
            data = content if isinstance(content, dict) else {}
        else:
            content = self._get("/videos/index", {"page": pg, "size": 24, "categories": tid_str, "sort": "post_date"}).get("content", {})
            data = content if isinstance(content, dict) else {}

        items = self._items(data)
        if not items and self.last_error:
            items = self._error_vod("分类失败")
        return {
            "list": items,
            "page": pg,
            "pagecount": data.get("last_page", pg) if isinstance(data, dict) else pg,
            "limit": 24,
            "total": data.get("total", 0) if isinstance(data, dict) else 0,
        }

    def detailContent(self, ids):
        vid = str(ids[0])
        if vid.startswith("err_"):
            return {"list": [{
                "vod_id": vid,
                "vod_name": "诊断详情",
                "vod_content": self.last_error or "接口请求失败",
                "vod_play_from": "提示",
                "vod_play_url": "说明$https://example.com/invalid.m3u8",
            }]}
        content = self._get("/videos/detail", {"id": vid}, allow_during_cooldown=True).get("content", {})
        c = content if isinstance(content, dict) else {}
        name = c.get("title") or vid
        pic = self._pic(c)
        tags = ",".join([i.get("tag", "") for i in c.get("tags", []) if isinstance(i, dict)])
        cats = ",".join([i.get("title", "") for i in c.get("categories", []) if isinstance(i, dict)])
        real_url = c.get("video_url") or c.get("m3u8_url") or c.get("play_url") or c.get("url") or vid
        return {"list": [{
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": pic,
            "type_name": cats,
            "vod_year": str(c.get("post_date", "")),
            "vod_area": "",
            "vod_remarks": self._time(c.get("duration", 0)),
            "vod_actor": tags,
            "vod_director": "",
            "vod_content": name,
            "vod_play_from": "直连",
            "vod_play_url": name + "$" + str(real_url),
        }]}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg or 1)
        content = self._get("/videos/search", {"keyword": key, "page": pg, "limit": 20}, allow_during_cooldown=True).get("content", {})
        data = content if isinstance(content, dict) else {}
        return {
            "list": self._items(data),
            "page": pg,
            "pagecount": data.get("last_page", 1) if isinstance(data, dict) else 1,
            "limit": 20,
            "total": data.get("total", 0) if isinstance(data, dict) else 0,
        }

    def searchContentPage(self, key, quick, pg):
        return self.searchContent(key, quick, pg)

    def playerContent(self, flag, id, vipFlags):
        self._ok()
        val = str(id).strip()
        if val.startswith("http"):
            url = val
        else:
            base = str((int(val) // 1000) * 1000) if val.isdigit() else (val[:-3] + "000" if len(val) > 3 else "0")
            url = "https://delivery.douyinpaly.com/hls/contents/videos/%s/%s/%s.mp4/index.m3u8" % (base, val, val)
        return {
            "parse": 0,
            "playUrl": "",
            "url": url,
            "header": {
                "User-Agent": self.ua,
                "Referer": self.site + "/",
                "Origin": self.site,
            },
        }

    def localProxy(self, param):
        return None
