# 大哥视频 FongMi 爬虫 v1.0.1（Rio，2026-12-28，Kavi 维护修复）
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
import base64
import gzip
import json
import re
import urllib.parse
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 0X1F40
RECT = 1.25
BRAND = "蝴蝶影视"
TG = "🦋 TG群: @tvshare23"
DIRECTOR = "🦋 蝴蝶影视"
PLAY_FROM = "蝴蝶专线"
UA = ("Mozil"+"la/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
DEFAULT_HOST = ('https:'+'//dage01.net')
FALLBACK_HOSTS = [
    ("https://"+"dage01.net"),
    ("h"+"ttps://dage.one")
]
NAV_URLS = [
    ('h'+'ttps://x99dh.github.io'),
    ("h"+"ttps://99dh.cfd"),
    ("htt"+"ps://99dh.site"),
    ('http'+'s://99dh.fit'),
    ("https:/"+"/99dh.ws"),
    ("https:"+"//x99dh.com")
]
CACHE_KEY = ("d"+"age_live_host_v4")
ORDERED_KEYS = [
    ("z_"+"gaoqing"),
    "z_jisu",
    "z_san",
    "z_si"
]


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def clean_ep_name(name):
    return re.sub(r"[\$#]", "", str(name or "").strip())


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.targetSiteName = "大哥视频"
        self.baseHost = DEFAULT_HOST
        self.host_ready = False
        self.options = {}
        self.zone_matrix = {
            ("z_gaoqin"+"g"): {
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
                "name": "高清一区",
                ("defa"+"ult_sub"): "56",
                "subs": [
                    {
                        "n": "亚洲有码",
                        "v": "56"
                    },
                    {
                        "n": "亚洲无码",
                        "v": "57"
                    },
                    {
                        "n": "亚洲主播",
                        "v": "58"
                    },
                    {
                        "n": "大陆高清",
                        "v": "60"
                    },
                    {
                        "n": "欧美高清",
                        "v": "61"
                    },
                    {
                        "n": "AI短剧",
                        "v": "109"
                    },
                    {
                        "n": "AI漫剧",
                        "v": "110"
                    },
                    {
                        "n": "AI视频",
                        "v": "111"
                    }
                ]
            },
            "z_jisu": {
                "name": "极速二区",
                ("def"+"ault_sub"): "102",
                "subs": [
                    {
                        "n": "中文字幕",
                        "v": "102"
                    },
                    {
                        "n": "日韩无码",
                        "v": "101"
                    },
                    {
                        "n": "国产自制",
                        "v": "103"
                    },
                    {
                        "n": "约炮偷拍",
                        "v": "104"
                    },
                    {
                        "n": "传媒剧情",
                        "v": "105"
                    },
                    {
                        "n": "强制乱伦",
                        "v": "106"
                    },
                    {
                        "n": "SM调教",
                        "v": "107"
                    },
                    {
                        "n": "剧情动漫",
                        "v": "108"
                    }
                ]
            },
            "z_san": {
                "name": "视频三区",
                ("de"+"fault_sub"): "83",
                "subs": [
                    {
                        "n": "国产制片",
                        "v": "83"
                    },
                    {
                        "n": "日本无码",
                        "v": "84"
                    },
                    {
                        "n": "中文字幕",
                        "v": "85"
                    },
                    {
                        "n": "AV剧情",
                        "v": "86"
                    },
                    {
                        "n": "长腿丝袜",
                        "v": "87"
                    },
                    {
                        "n": "邻家人妻",
                        "v": "88"
                    },
                    {
                        "n": "网红主播",
                        "v": "89"
                    },
                    {
                        "n": "国模私拍",
                        "v": "90"
                    }
                ]
            },
            "z_si": {
                "name": "视频四区",
                ('de'+'fault_sub'): "92",
                "subs": [
                    {
                        "n": "抖阴视频",
                        "v": "92"
                    },
                    {
                        "n": "网红头条",
                        "v": "93"
                    },
                    {
                        "n": "AV解说",
                        "v": "94"
                    },
                    {
                        "n": "制服诱惑",
                        "v": "95"
                    },
                    {
                        "n": "明星换脸",
                        "v": "96"
                    },
                    {
                        "n": "SM调教",
                        "v": "97"
                    },
                    {
                        "n": "女同性恋",
                        "v": "98"
                    },
                    {
                        "n": "VR视角",
                        "v": "99"
                    }
                ]
            }
        }

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        return None

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd", ('index.p'+'ng')))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _cache_get(self, key):
        try:
            return self.local.get(key)
        except Exception:
            return None

    def _cache_set(self, key, value):
        try:
            self.local.set(key, value)
        except Exception:
            pass

    def _cache_del(self, key):
        try:
            self.local.delete(key)
        except Exception:
            pass

    def _decompress(self, raw, enc=""):
        if not raw:
            return b""
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                return gzip.decompress(raw)
            except Exception:
                pass
        elif enc == "deflate":
            try:
                return zlib.decompress(raw)
            except Exception:
                try:
                    return zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return raw

    def _raw_get(self, url, headers):
        try:
            resp = self.net.req(
                url,
                {
                    "headers": headers,
                    "timeout": TIMEOUT_MS,
                    "buffer": 3
                }
            )
        except Exception:
            return -1, b"", ""
        if resp.get("error"):
            return -1, b"", ""
        code = resp.get("code", 0)
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        headers_out = resp.get("headers") or {}
        enc = ""
        if isinstance(headers_out, dict):
            enc = headers_out.get(("Conte"+"nt-Encoding"), "") or ""
            if not enc:
                enc = headers_out.get(('conten'+'t-encoding'), "") or ""
            if isinstance(enc, list):
                enc = enc[0] if enc else ""
        return code, raw, enc

    def _decode_text(self, raw, enc=""):
        decomp = self._decompress(raw, enc)
        try:
            return decomp.decode("utf-8"), decomp
        except Exception:
            return decomp.decode("latin1", errors="ignore"), decomp

    def _decode_page_payload(self, text):
        match = re.search(r'\("([A-Za-z0-9+/=]{1000,})",(\d+),(\d+)\)</script>', text or "")
        if not match:
            return text or ""
        seed = int(match.group(3)) & 4_294_967_295
        key = []
        for _ in range(256):
            seed ^= (seed << 13) & 4_294_967_295
            seed &= 0XFFFFFFFF
            seed ^= seed >> 17
            seed ^= (seed << 5) & 4294967295
            seed &= 4294967295
            key.append((seed >> 16) & 255)
        raw = base64.b64decode(match.group(1))
        xored = bytes(
            raw[i] ^ key[i & 255]
            for i in range(len(raw))
        )
        inflated = zlib.decompress(xored, -zlib.MAX_WBITS)
        return inflated.decode("utf-8", errors="ignore")

    def _page_headers(self, host):
        return {
            ('Use'+'r-Agent'): UA,
            "Referer": host + ('/li'+'st/102.html'),
            "Accept": ("t"+"ext/html"),
            ("Accept-L"+"anguage"): ("zh-C"+"N,zh;q=0.9,en;q=0.8"),
            ('Accept-'+'Encoding'): ('gzi'+'p, deflate'),
            "Cookie": ('x-index-'+'auth=authed'),
            ("Connect"+"ion"): ("keep-al"+"ive")
        }

    def _refresh_site_url_from_nav(self):
        for nav in NAV_URLS:
            code, raw, enc = self._raw_get(nav + "/", self._page_headers(nav))
            if not raw:
                continue
            html_text, _ = self._decode_text(raw, enc)
            blobs = re.findall(r"[A-Za-z0-9+/=]{500,}", html_text or "")
            for blob in blobs:
                try:
                    dec = base64.b64decode(blob).decode("utf-8", errors="ignore")
                    unq = urllib.parse.unquote(dec)
                    if self.targetSiteName not in unq:
                        continue
                    site_list = json.loads(unq)
                    if not isinstance(site_list, list):
                        continue
                    for item in site_list:
                        if not isinstance(item, dict):
                            continue
                        if str(item.get("name", "")).strip() != self.targetSiteName:
                            continue
                        candidates = []
                        urls = item.get("urls")
                        if isinstance(urls, list):
                            for entry in urls:
                                if isinstance(entry, dict) and entry.get("url"):
                                    candidates.append(str(entry.get("url")))
                        if item.get("url"):
                            candidates.append(str(item.get("url")))
                        for candidate in candidates:
                            parsed = urllib.parse.urlparse(candidate)
                            if parsed.scheme and parsed.netloc:
                                host = "%s://%s" % (parsed.scheme, parsed.netloc)
                                self.baseHost = host
                                self._cache_set(CACHE_KEY, host)
                                return host
                except Exception:
                    continue
        return ""

    def _host_candidates(self):
        hosts = []
        if isinstance(self.options, dict):
            override = self.options.get("host") or self.options.get("siteUrl") or self.options.get("web_url") or self.options.get(("req"+"uest_url")) or ""
            if override:
                hosts.append(str(override).strip().rstrip("/"))
                return hosts
        cached_host = self._cache_get(CACHE_KEY)
        if cached_host and str(cached_host).startswith("http"):
            hosts.append(str(cached_host).strip().rstrip("/"))
        for host in FALLBACK_HOSTS:
            if host not in hosts:
                hosts.append(host)
        return hosts

    def _fetch_page(self, path):
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
        hosts = self._host_candidates()
        for host in hosts:
            code, raw, enc = self._raw_get(host + path, self._page_headers(host))
            if code != 200 or not raw:
                continue
            text, _ = self._decode_text(raw, enc)
            try:
                decoded = self._decode_page_payload(text)
            except Exception:
                continue
            if "/play/" in decoded or "nx-title" in decoded:
                self.baseHost = host
                self._cache_set(CACHE_KEY, host)
                return decoded
        fresh = self._refresh_site_url_from_nav()
        if fresh and fresh not in hosts:
            code, raw, enc = self._raw_get(fresh + path, self._page_headers(fresh))
            if code == 200 and raw:
                text, _ = self._decode_text(raw, enc)
                try:
                    decoded = self._decode_page_payload(text)
                except Exception:
                    decoded = ""
                if "/play/" in decoded or "nx-title" in decoded:
                    self.baseHost = fresh
                    return decoded
        return ""

    def _clean_text(self, text):
        plain = re.sub(r"<[^>]+>", " ", str(text or ""))
        plain = plain.replace("&amp;", "&")
        plain = plain.replace("&quot;", '"')
        plain = plain.replace("&#39;", "'")
        plain = plain.replace("&lt;", "<")
        plain = plain.replace("&gt;", ">")
        plain = plain.replace("&nbsp;", " ")
        return re.sub(r"\s+", " ", plain).strip()

    def _parse_cards(self, page_html):
        items = []
        seen = set()
        pattern = re.compile(
            r'<a class="nx-card" href="/play/(\d+)\.html" title="([^"]*)">(.*?)</a>',
            re.S
        )
        for match in pattern.finditer(page_html or ""):
            vid = match.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            title = self._clean_text(match.group(2))
            inner = match.group(3) or ""
            img_match = re.search(r'<img src="([^"]+)"', inner)
            dur_match = re.search(r'<em class="nx-dur">([^<]+)</em>', inner)
            poster = img_match.group(1).replace("&amp;", "&") if img_match else ""
            duration = self._clean_text(dur_match.group(1)) if dur_match else ""
            if not title:
                continue
            items.append(
                {
                    "vod_id": vid,
                    "title": title,
                    "img": poster,
                    "duration": duration
                }
            )
        return items

    def _cards(self, items):
        vod_list = []
        for it in items:
            v_id = str(it.get("vod_id") or "")
            title = it.get("title", "")
            pic = it.get("img", "")
            duration = it.get("duration", "")
            if v_id and title:
                vod_list.append(
                    {
                        "vod_id": v_id,
                        "vod_name": title,
                        "vod_pic": pic,
                        ('vod_a'+'ctor'): TG,
                        ('vod_re'+'marks'): format_remarks(BRAND, duration),
                        "style": {
                            "type": "rect",
                            "ratio": RECT
                        }
                    }
                )
        return vod_list

    def _extract_stream_url(self, page_html):
        player_match = re.search(r'var player = unescape\("([^"]+)"\)', page_html or "")
        if not player_match:
            return ""
        player_path = urllib.parse.unquote(player_match.group(1))
        url_match = re.search(r"[?&]url=([0-9a-fA-F]+)", player_path)
        if not url_match:
            return ""
        try:
            return bytes.fromhex(url_match.group(1)).decode("utf-8", errors="ignore").strip()
        except Exception:
            return ""

    def homeContent(self, filter):
        classes = []
        for k in ORDERED_KEYS:
            classes.append(
                {
                    ("type"+"_name"): self.zone_matrix[k]["name"],
                    "type_id": k
                }
            )
        result = {
            "class": classes
        }
        if filter:
            filters = {}
            for k in ORDERED_KEYS:
                filters[k] = [
                    {
                        "key": "sub_id",
                        "name": "分类",
                        "init": self.zone_matrix[k][('de'+'fault_sub')],
                        "value": self.zone_matrix[k]["subs"]
                    }
                ]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        page_html = self._fetch_page(('/list/56'+'.html'))
        items = self._parse_cards(page_html)
        if not items:
            page_html = self._fetch_page(("/list/1"+"02.html"))
            items = self._parse_cards(page_html)
        return {
            "list": self._cards(items)
        }

    def categoryContent(self, tid, pg, filter, extend):
        zone_slug = str(tid).strip("/")
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        sub_id = ""
        if isinstance(extend, dict):
            sub_id = str(extend.get("sub_id", "") or "")
        if not sub_id:
            zone_info = self.zone_matrix.get(zone_slug)
            sub_id = zone_info[('d'+'efault_sub')] if zone_info else zone_slug
        if not sub_id.isdigit():
            sub_id = "56"
        if page > 1:
            path = ('/li'+'st/%s-%s.html') % (sub_id, page)
        else:
            path = ('/li'+'st/%s.html') % sub_id
        page_html = self._fetch_page(path)
        vod_list = self._cards(self._parse_cards(page_html))
        if not vod_list:
            return {
                "page": page,
                ("p"+"agecount"): 1,
                "limit": 20,
                "total": 0,
                "list": []
            }
        page_numbers = [
            int(num)
            for num in re.findall(r'href="/list/%s-(\d+)\.html"' % sub_id, page_html)
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
        ]
        page_count = max(page_numbers) if page_numbers else page
        if page_count < page:
            page_count = page
        return {
            "page": page,
            ("pagecoun"+"t"): page_count,
            "limit": len(vod_list),
            "total": len(vod_list),
            "list": vod_list
        }

    def _detail(self, video_id):
        clean_id = str(video_id).strip()
        if not clean_id.isdigit():
            return {
                "list": [],
                "msg": "找不到该影片"
            }
        detail_html = self._fetch_page(("/pla"+"y/%s.html") % clean_id)
        if not detail_html:
            return {
                "list": [],
                "msg": "找不到该影片"
            }
        title_match = re.search(r'<h1 class="nx-title">(.*?)</h1>', detail_html, re.S)
        title = self._clean_text(title_match.group(1)) if title_match else "视频详情"
        poster_match = re.search(r'property="og:image" content="([^"]+)"', detail_html)
        pic = poster_match.group(1).replace("&amp;", "&") if poster_match else ""
        intro_match = re.search(r'<div class="nx-intro"[^>]*>(.*?)</div>', detail_html, re.S)
        desc = self._clean_text(intro_match.group(1)) if intro_match else ""
        episode_html = self._fetch_page(('/play/%'+'s-1.html') % clean_id)
        play_url = self._extract_stream_url(episode_html)
        if not play_url:
            return {
                "list": [],
                "msg": "未找到播放地址"
            }
        related = self._parse_cards(detail_html)
        episodes = [
            "正片$%s" % play_url
        ]
        related_titles = []
        for rel in related:
            rel_id = str(rel.get("vod_id") or "")
            rel_title = str(rel.get("title") or "")
            if not rel_id or not rel_title or rel_id == clean_id:
                continue
            related_titles.append(rel_title)
            label = clean_ep_name(rel_title) or ("推荐" + rel_id)
            episodes.append(('%s$'+'%s@@@%s') % (label, rel_id, clean_ep_name(rel_title)))
        clean_title = clean_ep_name(title) or "视频详情"
        brand_lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.baseHost,
            "━" * 28
        ]
        if desc:
            body = desc.replace("导演", "")
        else:
            body_lines = [
                "标题：" + clean_title,
                "分类：",
                "片源：" + PLAY_FROM,
                "编号：" + clean_id,
                "相关推荐：" + "、".join(related_titles[:6])
            ]
            body = "\n".join(body_lines)
        full_desc = "\n".join(brand_lines) + "\n" + body
        escaped_desc = full_desc.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        vod = {
            "vod_id": clean_id,
            "vod_name": clean_title,
            "vod_pic": pic,
            "vod_bg": pic,
            ('vod_back'+'ground'): pic,
            ("vod_ban"+"ner"): pic,
            ("vod_act"+"or"): TG,
            ("vod"+"_director"): DIRECTOR,
            ('vod_r'+'emarks'): format_remarks(BRAND, ""),
            ('vod_co'+'ntent'): escaped_desc,
            ("vod_"+"play_from"): PLAY_FROM,
            ('vo'+'d_play_url'): "#".join(episodes)
        }
        return {
            "list": [
                vod
            ]
        }

    def detailContent(self, ids):
        if not ids:
            return {
                "list": []
            }
        try:
            responses = [
                self._detail(video_id)
                for video_id in ids
            ]
        except Exception as e:
            return {
                "list": [],
                "msg": str(e)
            }
        for response in responses:
            if not response.get("list"):
                return {
                    "list": [],
                    "msg": response.get("msg") or "找不到该影片"
                }
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        return {
            "list": merged
        }

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if not raw:
            return {
                "parse": 0,
                "msg": "缺少播放标识"
            }
        if "@@@" in raw:
            rel_id = raw.split("@@@", 1)[0].strip()
            if not rel_id.isdigit():
                return {
                    "parse": 0,
                    "msg": "缺少播放标识"
                }
            episode_html = self._fetch_page(('/play/%s'+'-1.html') % rel_id)
            raw = self._extract_stream_url(episode_html)
            if not raw:
                return {
                    "parse": 0,
                    "msg": "未找到播放地址"
                }
        stream_url = raw.strip()
        if not stream_url.startswith("http"):
            return {
                "parse": 0,
                "msg": "未找到播放地址"
            }
        low_url = stream_url.lower()
        if ".m3u8" not in low_url and ".mp4" not in low_url:
            joiner = "&" if "?" in stream_url else "?"
            stream_url = stream_url + joiner + ("format="+".m3u8")
        return {
            "parse": 0,
            "playUrl": "",
            "url": stream_url,
            "header": {
                ('U'+'ser-Agent'): UA,
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
                "Referer": ('htt'+'ps://vostrely.com/')
            }
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page_int = int(pg)
        except Exception:
            page_int = 1
        if page_int < 1:
            page_int = 1
        key_text = str(key or "").strip()
        if not key_text:
            return {
                "page": page_int,
                ('pag'+'ecount'): 1,
                "limit": 20,
                "total": 0,
                "list": []
            }
        if page_int > 1:
            return {
                "page": page_int,
                ("p"+"agecount"): 1,
                "limit": 20,
                "total": 0,
                "list": []
            }
        path = ("/search?"+"kw=") + urllib.parse.quote(key_text)
        page_html = self._fetch_page(path)
        vod_list = self._cards(self._parse_cards(page_html))
        if not vod_list:
            return {
                "page": page_int,
                ("page"+"count"): 1,
                "limit": 20,
                "total": 0,
                "list": []
            }
        return {
            "page": page_int,
            ('pagecou'+'nt'): 1,
            "limit": len(vod_list),
            "total": len(vod_list),
            "list": vod_list
        }

    def action(self, action):
        return {
            "msg": "大哥视频自愈蜘蛛运行正常"
        }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            ('tex'+'t/plain; charset=utf-8'),
            ('Proxy no'+'t configured'),
            {}
        ]

# --- System Signature ---
#‍​​‌‌‌​​‌​​‌‌​​‌​​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌‌​​‌​​‌‌​‌‌‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​​‌​‍
