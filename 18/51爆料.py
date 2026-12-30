# -*- coding: utf-8 -*-
"""
51爆料 - 蜂蜜影视 / FongMi / TVBox Python 接口（修复版）

修复内容：
1. 源码中文乱码（UTF-8 被按 GBK 解码后又存成 UTF-8）全部还原，并加 coding 声明；
2. 网页响应强制按 UTF-8 解码（requests 默认猜编码会把中文标题变乱码）；
3. 去掉硬依赖：requests / pyquery / Crypto 缺失时自动降级
   （urllib 抓取、标准库 HTML 解析、封面不解密直出），
   避免某个库在蜂蜜影视的 Chaquopy 环境里不存在时整个源加载失败；
4. base.spider 不存在时用本地最小基类兜底，getProxyUrl 拿不到时直出原地址；
5. host 尾斜杠、相对链接拼接、搜索关键词未 URL 编码等问题一并修正；
6. detailContent 补齐 vod_id / vod_name / vod_pic，避免详情页空白。
"""
import hashlib
import html as html_lib
import json
import re
import sys
from base64 import b64decode, b64encode
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlparse

try:
    import requests
except Exception:
    requests = None

try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import unpad
except Exception:
    AES = None
    unpad = None

if '..' not in sys.path:
    sys.path.append('..')
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def getProxyUrl(self):
            return ''


# ---------------------------------------------------------------------------
# 标准库迷你 DOM + 选择器（替代 pyquery，只支持本源用到的选择器语法：
# tag / .class / #id / 后代 / 逗号分组）
# ---------------------------------------------------------------------------
_VOID_TAGS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
              'link', 'meta', 'param', 'source', 'track', 'wbr'}


class _Node(object):
    __slots__ = ('tag', 'attrs', 'children', 'parent')

    def __init__(self, tag, attrs=None, parent=None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children = []
        self.parent = parent

    def text(self):
        parts = []
        for child in self.children:
            parts.append(child if isinstance(child, str) else child.text())
        return ' '.join(''.join(parts).split())

    def outer_html(self):
        attrs = ''.join(
            ' {}="{}"'.format(k, html_lib.escape(str(v), quote=True))
            for k, v in self.attrs.items() if v is not None
        )
        inner = ''.join(
            html_lib.escape(c) if isinstance(c, str) else c.outer_html()
            for c in self.children
        )
        return '<{0}{1}>{2}</{0}>'.format(self.tag, attrs, inner)


class _DomParser(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.root = _Node('[document]')
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, dict(attrs), self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in _VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(_Node(tag, dict(attrs), self.stack[-1]))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if data:
            self.stack[-1].children.append(data)


def _parse_simple(selector):
    tag, id_, classes = None, None, []
    for token in re.findall(r'[#.]?[\w-]+', selector):
        if token.startswith('#'):
            id_ = token[1:]
        elif token.startswith('.'):
            classes.append(token[1:])
        else:
            tag = token.lower()
    return tag, id_, classes


def _match_simple(node, simple):
    tag, id_, classes = simple
    if tag and node.tag != tag:
        return False
    if id_ and node.attrs.get('id') != id_:
        return False
    node_classes = (node.attrs.get('class') or '').split()
    return all(c in node_classes for c in classes)


def _match_chain(node, chain):
    if not _match_simple(node, chain[-1]):
        return False
    idx = len(chain) - 2
    parent = node.parent
    while idx >= 0 and parent is not None:
        if _match_simple(parent, chain[idx]):
            idx -= 1
        parent = parent.parent
    return idx < 0


def _descendants(node):
    for child in node.children:
        if isinstance(child, _Node):
            yield child
            for sub in _descendants(child):
                yield sub


class _PQ(object):
    """pyquery 的最小替代，接口与本源的用法保持一致。"""

    def __init__(self, nodes):
        self.nodes = list(nodes)

    def __call__(self, selector):
        return self.find(selector)

    def find(self, selector):
        chains = [[_parse_simple(p) for p in group.split()]
                  for group in selector.split(',') if group.strip()]
        found, seen = [], set()
        for root in self.nodes:
            for node in _descendants(root):
                if id(node) in seen:
                    continue
                if any(_match_chain(node, chain) for chain in chains):
                    seen.add(id(node))
                    found.append(node)
        return _PQ(found)

    def items(self):
        for node in self.nodes:
            yield _PQ([node])

    def eq(self, index):
        if -len(self.nodes) <= index < len(self.nodes):
            return _PQ([self.nodes[index]])
        return _PQ([])

    def attr(self, name):
        if not self.nodes:
            return None
        return self.nodes[0].attrs.get(name)

    def text(self):
        return ' '.join(n.text() for n in self.nodes if n.text())

    def parents(self):
        result, node = [], self.nodes[0].parent if self.nodes else None
        while node is not None and node.tag != '[document]':
            result.append(node)
            node = node.parent
        return _PQ(result)

    def is_(self, selector):
        return bool(self.nodes) and _match_simple(
            self.nodes[0], _parse_simple(selector))

    def outer_html(self):
        return self.nodes[0].outer_html() if self.nodes else ''

    def __bool__(self):
        return bool(self.nodes)

    __nonzero__ = __bool__

    def __len__(self):
        return len(self.nodes)


def pq(data):
    if isinstance(data, _PQ):
        return data
    if isinstance(data, bytes):
        data = data.decode('utf-8', 'ignore')
    parser = _DomParser()
    parser.feed(data or '')
    parser.close()
    return _PQ([parser.root])


# ---------------------------------------------------------------------------
# 响应包装：统一 status_code / content / text(UTF-8) / url
# ---------------------------------------------------------------------------
class _Resp(object):
    def __init__(self, status_code, content, url):
        self.status_code = status_code
        self.content = content or b''
        self.url = url

    @property
    def text(self):
        try:
            return self.content.decode('utf-8')
        except UnicodeDecodeError:
            return self.content.decode('gb18030', 'ignore')


img_cache = {}


class Spider(BaseSpider):

    def __init__(self, *args, **kwargs):
        try:
            BaseSpider.__init__(self, *args, **kwargs)
        except Exception:
            pass
        self.proxies = {}
        self.headers = {}
        self.host = 'https://www.51baoliao01.com'

    # ---------------- 框架接口 ----------------
    def init(self, *args):
        extend = ''
        for arg in args:
            if isinstance(arg, str) and arg:
                extend = arg
        try:
            parsed = json.loads(extend) if extend else {}
            self.proxies = parsed if isinstance(parsed, dict) else {}
        except Exception:
            self.proxies = {}
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,'
                      'image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Connection': 'keep-alive',
            'Cache-Control': 'no-cache',
        }
        self.host = self.get_working_host()
        self.headers.update({'Origin': self.host, 'Referer': self.host + '/'})
        print('使用站点: {}'.format(self.host))

    def getName(self):
        return '🌟 51爆料|终极完美版'

    def getDependence(self):
        return ''

    def isVideoFormat(self, url):
        return any(ext in (url or '') for ext in ['.m3u8', '.mp4', '.ts'])

    def manualVideoCheck(self):
        return False

    def destroy(self):
        img_cache.clear()

    def action(self, action=''):
        return {'list': []}

    # ---------------- 网络 ----------------
    def _fetch(self, url, timeout=15):
        if requests is not None:
            resp = requests.get(url, headers=self.headers,
                                proxies=self.proxies or None, timeout=timeout)
            return _Resp(resp.status_code, resp.content, resp.url)
        import urllib.error
        import urllib.request
        handlers = []
        if self.proxies:
            handlers.append(urllib.request.ProxyHandler(self.proxies))
        opener = urllib.request.build_opener(*handlers)
        req = urllib.request.Request(url, headers=self.headers)
        try:
            with opener.open(req, timeout=timeout) as resp:
                return _Resp(resp.status, resp.read(), resp.geturl())
        except urllib.error.HTTPError as exc:
            return _Resp(exc.code, exc.read(), exc.geturl())

    def get_working_host(self):
        dynamic_urls = [
            'https://www.51baoliao01.com',
            'https://breathe.ptkpaacnk.cc',
            'https://behind.ptkpaacnk.cc',
            'https://all.ptkpaacnk.cc',
        ]
        for url in dynamic_urls:
            try:
                response = self._fetch(url + '/', timeout=10)
                if response.status_code == 200:
                    final = urlparse(response.url or url)
                    return '{}://{}'.format(final.scheme, final.netloc)
            except Exception:
                continue
        return dynamic_urls[0]

    def _abs(self, href):
        return urljoin(self.host + '/', href or '')

    # ---------------- 首页 / 分类 / 搜索 ----------------
    def homeContent(self, filter=False):
        try:
            response = self._fetch(self.host + '/')
            if response.status_code != 200:
                return {'class': [], 'filters': {}, 'list': []}
            data = pq(response.text)

            classes, seen = [], set()
            for selector in ['.category-list ul li', '.nav-menu li',
                             '.menu li', 'nav ul li']:
                for k in data(selector).items():
                    link = k('a')
                    href = (link.attr('href') or '').strip()
                    name = (link.text() or '').strip()
                    if not href or href in ('#', '/') or not name:
                        continue
                    if href.startswith('javascript:') or href in seen:
                        continue
                    seen.add(href)
                    classes.append({'type_name': name, 'type_id': href})
                if classes:
                    break

            if not classes:
                classes = [{'type_name': '最新', 'type_id': '/latest/'},
                           {'type_name': '热门', 'type_id': '/hot/'}]

            return {'class': classes, 'filters': {},
                    'list': self.getlist(data('#index article, article'))}
        except Exception:
            return {'class': [], 'filters': {}, 'list': []}

    def homeVideoContent(self):
        try:
            response = self._fetch(self.host + '/')
            if response.status_code != 200:
                return {'list': []}
            return {'list': self.getlist(pq(response.text)('#index article, article'))}
        except Exception:
            return {'list': []}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = int(pg) if pg else 1
            if '@folder' in tid:
                v = self.getfod(tid.replace('@folder', ''))
                return {'list': v, 'page': 1, 'pagecount': 1,
                        'limit': 90, 'total': len(v)}

            base_url = self._abs(tid).rstrip('/')
            url = base_url + '/' if pg == 1 else '{}/{}/'.format(base_url, pg)

            response = self._fetch(url)
            if response.status_code != 200:
                return {'list': [], 'page': pg, 'pagecount': 9999,
                        'limit': 90, 'total': 0}

            videos = self.getlist(
                pq(response.text)('#archive article, #index article, article'), tid)
            return {'list': videos, 'page': pg, 'pagecount': 9999,
                    'limit': 90, 'total': 999999}
        except Exception:
            return {'list': [], 'page': pg if pg else 1, 'pagecount': 9999,
                    'limit': 90, 'total': 0}

    def searchContent(self, key, quick=False, pg='1'):
        try:
            # 兼容部分壳 searchContent(关键词, 页码) 的签名
            if pg in ('1', 1, None) and isinstance(quick, (int, str)) \
                    and str(quick).isdigit():
                pg = quick
            pg = int(pg) if pg else 1
            url = '{}/search/{}/'.format(self.host, quote(str(key), safe=''))
            if pg > 1:
                url = '{}{}/'.format(url, pg)
            response = self._fetch(url)
            videos = self.getlist(pq(response.text)('article'))
            return {'list': videos, 'page': pg, 'pagecount': 9999,
                    'limit': 90, 'total': 999999}
        except Exception:
            return {'list': [], 'page': 1, 'pagecount': 9999,
                    'limit': 90, 'total': 0}

    # ---------------- 详情 / 播放 ----------------
    def detailContent(self, ids):
        try:
            if isinstance(ids, (list, tuple)):
                raw_id = str(ids[0]) if ids else ''
            else:
                raw_id = str(ids or '')
            url = self._abs(raw_id)
            response = self._fetch(url)
            data = pq(response.text)

            plist, used_names = [], set()
            for c, k in enumerate(data('.dplayer').items(), start=1):
                try:
                    config_attr = k.attr('data-config')
                    if not config_attr:
                        continue
                    config = json.loads(config_attr)
                    video_url = config.get('video', {}).get('url', '')
                    if not video_url:
                        continue
                    ep_name = ''
                    parent = k.parents().eq(0)
                    for _ in range(4):
                        if not parent:
                            break
                        heading = parent.find('h2, h3, h4').eq(0).text().strip()
                        if heading:
                            ep_name = heading
                            break
                        parent = parent.parents().eq(0)
                    base_name = ep_name or '视频{}'.format(c)
                    name, count = base_name, 2
                    while name in used_names:
                        name = '{} {}'.format(base_name, count)
                        count += 1
                    used_names.add(name)
                    plist.append('{}${}'.format(name, self._abs(video_url)))
                except Exception:
                    continue

            if not plist:
                keywords = ['点击观看', '观看', '播放', '视频',
                            '第一张', '第二张', '第三张', '第四张', '第五张',
                            '第六张', '第七张', '第八张', '第九张', '第十张']
                for i, link in enumerate(data('.post-content a, article a').items(), 1):
                    link_text = link.text().strip()
                    link_href = link.attr('href')
                    if link_href and any(kw in link_text for kw in keywords):
                        ep_name = link_text.replace('点击观看：', '') \
                                           .replace('点击观看', '').strip()
                        plist.append('{}${}'.format(
                            ep_name or '视频{}'.format(i), self._abs(link_href)))

            play_url = '#'.join(plist) if plist else '未找到视频源${}'.format(url)

            vod_name = (data('.post-title').text() or data('h1').text()
                        or '51爆料').strip()
            vod_pic = self.getimg('', data('article').eq(0),
                                  data('article').eq(0).outer_html())

            vod_content = ''
            try:
                tags, seen_names, seen_ids = [], set(), set()
                candidates = []
                for k in data('.tags a, .keywords a, .post-tags a').items():
                    title, href = k.text().strip(), k.attr('href')
                    if title and href:
                        candidates.append({'name': title, 'id': href})
                candidates.sort(key=lambda x: len(x['name']), reverse=True)
                for item in candidates:
                    if item['id'] in seen_ids:
                        continue
                    if any(item['name'] in seen for seen in seen_names):
                        continue
                    target = json.dumps({'id': item['id'], 'name': item['name']},
                                        ensure_ascii=False)
                    tags.append('[a=cr:{}/]{}[/a]'.format(target, item['name']))
                    seen_names.add(item['name'])
                    seen_ids.add(item['id'])
                vod_content = ' '.join(tags) if tags else vod_name
            except Exception:
                vod_content = '获取标签失败'

            return {'list': [{
                'vod_id': raw_id,
                'vod_name': vod_name,
                'vod_pic': vod_pic,
                'vod_play_from': '51爆料',
                'vod_play_url': play_url,
                'vod_content': vod_content or vod_name,
            }]}
        except Exception:
            return {'list': [{'vod_id': '', 'vod_name': '51爆料',
                              'vod_play_from': '51爆料',
                              'vod_play_url': '获取失败$'}]}

    def playerContent(self, flag, id, vipFlags=None):
        url = str(id or '')
        parse = 0 if self.isVideoFormat(url) else 1
        if '.m3u8' in url and self.proxies:
            # 与原版一致：配了代理才走本地代理转发，否则直连播放
            url = self._proxy_url(url, 'm3u8')
        return {'parse': parse, 'jx': parse, 'url': url,
                'header': dict(self.headers)}

    # ---------------- 本地代理 ----------------
    def _proxy_base(self):
        try:
            base = BaseSpider.getProxyUrl(self)
        except Exception:
            base = ''
        return base or ''

    def _proxy_url(self, data, type='m3u8'):
        base = self._proxy_base()
        if data and base:
            sep = '&' if '?' in base else '?'
            return '{}{}url={}&type={}'.format(base, sep, self.e64(data), type)
        return data

    def proxy(self, param=None):
        # 部分壳用 proxy(params) 调本地代理，与 localProxy 等价
        if isinstance(param, dict):
            return self.localProxy(param)
        return [404, 'text/plain', b'']

    def localProxy(self, param=None):
        try:
            if isinstance(param, str):
                from urllib.parse import parse_qsl
                param = dict(parse_qsl(param))
            param = param or {}
            type_ = param.get('type')
            url = param.get('url') or ''
            if type_ == 'cache':
                content = img_cache.get(param.get('key'))
                if content:
                    return [200, 'image/jpeg', content]
                return [404, 'text/plain', b'Expired']
            if type_ == 'img':
                real_url = url if url.startswith('http') else self.d64(url)
                res = self._fetch(real_url, timeout=10)
                return [200, 'image/jpeg', self.aesimg(res.content)]
            if type_ == 'm3u8':
                return self.m3Proxy(url)
            return self.tsProxy(url)
        except Exception:
            return [404, 'text/plain', b'']

    def m3Proxy(self, url):
        real_url = url if url.startswith('http') else self.d64(url)
        res = self._fetch(real_url)
        lines = []
        for line in res.text.split('\n'):
            stripped = line.strip()
            if stripped and not stripped.startswith('#'):
                lines.append(self._proxy_url(urljoin(res.url, stripped), 'ts'))
            else:
                lines.append(line)
        return [200, 'application/vnd.apple.mpegurl', '\n'.join(lines)]

    def tsProxy(self, url):
        real_url = url if url.startswith('http') else self.d64(url)
        return [200, 'video/mp2t', self._fetch(real_url).content]

    def e64(self, text):
        return b64encode(str(text).encode('utf-8')).decode('ascii')

    def d64(self, text):
        return b64decode(str(text).encode('ascii')).decode('utf-8')

    def aesimg(self, data):
        if AES is None or len(data) < 16:
            return data
        keys = [(b'f5d965df75336270', b'97b60394abc2fbe1'),
                (b'75336270f5d965df', b'abc2fbe197b60394')]
        for k, v in keys:
            for mode, kwargs in ((AES.MODE_CBC, {'iv': v}), (AES.MODE_ECB, {})):
                try:
                    dec = unpad(AES.new(k, mode, **kwargs).decrypt(data), 16)
                    if dec.startswith(b'\xff\xd8') or dec.startswith(b'\x89PNG'):
                        return dec
                except Exception:
                    pass
        return data

    # ---------------- 列表解析 ----------------
    def getlist(self, data, tid=''):
        videos, seen = [], set()
        is_folder = '/mrdg' in (tid or '')
        for k in data.items():
            card_html = k.outer_html()
            a = k if k.is_('a') else k('a').eq(0)
            href = a.attr('href')
            title = (k('h2').text() or k('.entry-title').text()
                     or k('.post-title').text())
            if not title and k.is_('a'):
                title = k.text()
            if not href or not title or href in seen:
                continue
            seen.add(href)
            vod = {
                'vod_id': href + ('@folder' if is_folder else ''),
                'vod_name': title.strip(),
                'vod_pic': self.getimg(k('script').text(), k, card_html),
                'vod_remarks': k('time').text() or '',
                'style': {'type': 'rect', 'ratio': 1.33},
            }
            if is_folder:
                vod['vod_tag'] = 'folder'
            videos.append(vod)
        return videos

    def getfod(self, id):
        data = pq(self._fetch(self._abs(id)).text)
        videos = []
        for i, h2 in enumerate(data('.post-content h2').items()):
            p_txt = data('.post-content p').eq(i * 2)
            p_img = data('.post-content p').eq(i * 2 + 1)
            videos.append({
                'vod_id': p_txt('a').attr('href') or '',
                'vod_name': p_txt.text().strip(),
                'vod_pic': self.getimg('', p_img, p_img.outer_html()),
                'vod_remarks': h2.text().strip(),
            })
        return videos

    def getimg(self, text, elem=None, html_content=None):
        m = re.search(r"loadBannerDirect\('([^']+)'", text or '')
        if m:
            return self._proc_url(m.group(1))
        if html_content is None and elem is not None:
            html_content = elem.outer_html()
        if not html_content:
            return ''
        html_content = html_content.replace('&quot;', '"') \
                                   .replace('&apos;', "'") \
                                   .replace('&amp;', '&')
        if 'data:image' in html_content:
            m = re.search(r'(data:image/[a-zA-Z0-9+/=;,]+)', html_content)
            if m:
                return self._proc_url(m.group(1))
        m = re.search(r'(https?://[^\s"\'\)]+\.(?:jpg|png|jpeg|webp))',
                      html_content, re.I)
        if m:
            return self._proc_url(m.group(1))
        m = re.search(r'url\s*\(\s*[\'"]?([^"\'\)]+)[\'"]?\s*\)',
                      html_content, re.I)
        if m:
            return self._proc_url(m.group(1))
        return ''

    def _proc_url(self, url):
        if not url:
            return ''
        url = url.strip('\'" ')
        if url.startswith('data:'):
            try:
                _, b64_str = url.split(',', 1)
                raw = b64decode(b64_str)
                if not (raw.startswith(b'\xff\xd8')
                        or raw.startswith(b'\x89PNG')
                        or raw.startswith(b'GIF8')):
                    raw = self.aesimg(raw)
                if not self._proxy_base():
                    return url
                if len(img_cache) > 200:
                    img_cache.clear()
                key = hashlib.md5(raw).hexdigest()
                img_cache[key] = raw
                base = self._proxy_base()
                sep = '&' if '?' in base else '?'
                return '{}{}type=cache&key={}'.format(base, sep, key)
            except Exception:
                return ''
        return self._proxy_url(self._abs(url), 'img')
