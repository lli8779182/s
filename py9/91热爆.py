import sys
import json
import urllib3
import requests

# 禁用SSL警告，防止部分安卓TV环境证书报错导致请求失败
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


class Spider(BaseSpider):
    # 最新可用防盗链域名池（自动轮询可用域名）
    sites = [
        "https://91rb.ytuv5d.icu",
        "https://91rb.rsku99.icu",
        "https://91rb.m8xx63.icu",
        "https://91rb.5vc5v6.icu",
        "https://91rb.com"
    ]
    api = "https://api.vuecloudrb.com"
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

    def getName(self):
        return "91热爆"

    def init(self, extend=""):
        self.site = self.sites[0]
        if extend and extend.startswith("http"):
            # 支持在配置的 ext 参数中直接传入自定义最新域名
            self.site = extend.strip().rstrip("/")
        self.headers = self._make_headers(self.site)

    def _make_headers(self, site):
        return {
            "User-Agent": self.ua,
            "Accept": "application/json, text/plain, */*",
            "Referer": site + "/",
            "Origin": site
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

    def _get(self, path, params=None):
        self._ok()
        # 如果当前 Referer 域名被拒，自动尝试备用域名池
        try_sites = [self.site] + [s for s in self.sites if s != self.site]
        for s in try_sites:
            try:
                headers = self._make_headers(s)
                r = requests.get(
                    self.api + path,
                    headers=headers,
                    params=params or {},
                    timeout=10,
                    verify=False
                )
                if r.status_code == 200:
                    res = r.json()
                    if res:
                        self.site = s
                        self.headers = headers
                        return res
            except Exception:
                continue
        return {}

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
                or data.get("list_new", {}).get("data")
                or data.get("list_hot", {}).get("data")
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
                "vod_remarks": self._time(i.get("duration", 0))
            })
        return res

    def homeContent(self, filter):
        cls = [
            {"type_id": "all", "type_name": "推荐"},
            {"type_id": "new", "type_name": "最新"},
            {"type_id": "hot", "type_name": "热门"}
        ]
        try:
            c = self._get("/videos/classification", {
                "page": 1,
                "size": 50,
                "categories": 0,
                "sort": "post_date"
            }).get("content", [])
            if isinstance(c, list):
                cls += [
                    {"type_id": str(i.get("category_id")), "type_name": i.get("title", "")}
                    for i in c if isinstance(i, dict) and i.get("category_id")
                ]
        except Exception:
            pass

        data = self._get("/videos/index_byall", {
            "page": 1,
            "size": 24,
            "categories": 0,
            "sort": "post_date"
        }).get("content", {})

        list_data = data.get("list_new", {}) if isinstance(data, dict) else {}
        return {"class": cls, "list": self._items(list_data)}

    def homeVideoContent(self):
        data = self._get("/videos/index_byall", {
            "page": 1,
            "size": 24,
            "categories": 0,
            "sort": "post_date"
        }).get("content", {})
        list_data = data.get("list_new", {}) if isinstance(data, dict) else {}
        return {"list": self._items(list_data)}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        tid_str = str(tid)
        if tid_str == "all":
            data = self._get("/videos/index", {"page": pg, "size": 24}).get("content", {})
        elif tid_str == "new":
            res = self._get("/videos/index_byall", {"page": pg, "size": 24, "categories": 0, "sort": "post_date"}).get("content", {})
            data = res.get("list_new", {}) if isinstance(res, dict) else {}
        elif tid_str == "hot":
            res = self._get("/videos/index_byall", {"page": pg, "size": 24, "categories": 0, "sort": "video_viewed"}).get("content", {})
            data = res.get("list_hot", {}) if isinstance(res, dict) else {}
        elif tid_str.startswith("tag_"):
            data = self._get("/videos/list_bytags", {"page": pg, "size": 24, "categories": 0, "sort": "post_date", "tags": tid_str[4:]}).get("content", {})
        else:
            data = self._get("/videos/index", {"page": pg, "size": 24, "categories": tid_str, "sort": "post_date"}).get("content", {})

        if not isinstance(data, dict):
            data = {}
        return {
            "list": self._items(data),
            "page": pg,
            "pagecount": data.get("last_page", pg),
            "limit": 24,
            "total": data.get("total", 0)
        }

    def detailContent(self, ids):
        vid = str(ids[0])
        c = self._get("/videos/detail", {"id": vid}).get("content", {})
        if not isinstance(c, dict):
            c = {}

        name = c.get("title") or vid
        pic = self._pic(c)
        tags = ",".join([i.get("tag", "") for i in c.get("tags", []) if isinstance(i, dict)])
        cats = ",".join([i.get("title", "") for i in c.get("categories", []) if isinstance(i, dict)])

        # 优先提取详情接口返回的真实播放链接，如果没有再传递 vid 交给 playerContent 拼接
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
            "vod_play_url": name + "$" + str(real_url)
        }]}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg or 1)
        data = self._get("/videos/search", {"keyword": key, "page": pg, "limit": 20}).get("content", {})
        if not isinstance(data, dict):
            data = {}
        return {
            "list": self._items(data),
            "page": pg,
            "pagecount": data.get("last_page", 1),
            "limit": 20,
            "total": data.get("total", 0)
        }

    def searchContentPage(self, key, quick, pg):
        return self.searchContent(key, quick, pg)

    def playerContent(self, flag, id, vipFlags):
        self._ok()
        val = str(id).strip()
        if val.startswith("http"):
            url = val
        else:
            # 兜底拼接规则
            base = str((int(val) // 1000) * 1000) if val.isdigit() else (val[:-3] + "000" if len(val) > 3 else "0")
            url = "https://delivery.douyinpaly.com/hls/contents/videos/%s/%s/%s.mp4/index.m3u8" % (base, val, val)

        return {
            "parse": 0,
            "playUrl": "",
            "url": url,
            "header": {
                "User-Agent": self.ua,
                "Referer": self.site + "/",
                "Origin": self.site
            }
        }

    def localProxy(self, param):
        return None
