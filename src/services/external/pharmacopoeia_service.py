"""
中国药典（2020版）服务
数据源：国家药典委员会 ydz.chp.org.cn
提供搜索列表、条目详情、官方链接生成与 HTML 清洗。
"""
import json
import re
import logging
import requests
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE_URL = "https://ydz.chp.org.cn"
SEARCH_TIMEOUT = 5
DETAIL_TIMEOUT = 5


def generate_official_link(book_id: int, entry_id: int) -> str:
    """
    生成药典官方跳转链接。
    格式：https://ydz.chp.org.cn/#/item?bookId={bookId}&entryId={entryId}
    参数来自搜索 API（POST /front-api/search）返回的 bookId 与 id（即 entryId）。
    """
    return f"{BASE_URL}/#/item?bookId={int(book_id)}&entryId={int(entry_id)}"


def clean_html_to_text(html: str) -> str:
    """将药典 HTML 转为纯文本/简易 Markdown，便于 LLM 总结。"""
    if not html or not html.strip():
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_html_to_markdown(html: str) -> str:
    """将药典 HTML 转为简易 Markdown（保留标题、加粗等）。"""
    if not html or not html.strip():
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    for p in soup.find_all("p"):
        p.insert_before("\n")
    for b in soup.find_all("b"):
        b.string = f"**{b.get_text()}**" if b.get_text() else ""
    text = soup.get_text(separator=" ", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" +", " ", text)
    return text.strip()


class PharmacopoeiaService:
    """中国药典（2020版）查询服务"""

    @classmethod
    def search(cls, keyword: str) -> Dict[str, Any]:
        """
        根据药名模糊搜索。
        过滤 directoryTitle == "品名目次" 的无效索引。
        返回 { total, list: [{ id, directoryTitle, bookName, title, textContent, partTitle, sourceUrl }, ...] }
        """
        out = {"total": 0, "list": []}
        if not keyword or not keyword.strip():
            return out
        keyword = keyword.strip()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Origin": BASE_URL,
            "Referer": f"{BASE_URL}/",
        }
        try:
            # 药典官网：先尝试 POST，再尝试 GET
            url_post = f"{BASE_URL}/front-api/search"
            data = None
            try:
                resp = requests.post(url_post, json={"keyword": keyword}, headers={**headers, "Content-Type": "application/json"}, timeout=SEARCH_TIMEOUT)
                if resp.status_code == 200:
                    data = resp.json()
            except Exception:
                pass
            if not data or data.get("code") != 200:
                try:
                    resp = requests.get(f"{BASE_URL}/front-api/search", params={"keyword": keyword}, headers=headers, timeout=SEARCH_TIMEOUT)
                    if resp.status_code == 200:
                        data = resp.json()
                except Exception:
                    pass
            if not data or data.get("code") != 200:
                return out
            raw_list = data.get("data", {}).get("list") or data.get("data") or []
            total = data.get("data", {}).get("total") or len(raw_list)
            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                dir_title = (item.get("directoryTitle") or "").strip()
                if dir_title == "品名目次":
                    continue
                # 搜索 API 返回：id/entryId 即条目 ID，bookId/bookid 即书部（1 一部、2 二部）
                entry_id_raw = item.get("id") or item.get("entryId") or item.get("entryid")
                book_id_raw = item.get("bookId") or item.get("bookid")
                if entry_id_raw is None:
                    continue
                try:
                    entry_id = int(entry_id_raw)
                    book_id = int(book_id_raw) if book_id_raw is not None else 1
                except (TypeError, ValueError):
                    entry_id = entry_id_raw
                    book_id = book_id_raw if book_id_raw is not None else 1
                title = (item.get("title") or "").strip()
                if not title and item.get("name"):
                    title = item.get("name", "").strip()
                text_content = (item.get("textContent") or item.get("content") or "").strip()
                part_title = (item.get("partTitle") or "").strip()
                source_url = (item.get("sourceUrl") or "").strip() or generate_official_link(book_id, entry_id)
                out["list"].append({
                    "id": entry_id,
                    "bookId": book_id,
                    "directoryTitle": dir_title or "药典",
                    "bookName": item.get("bookName") or "中华人民共和国药典：2020年版．一部",
                    "title": title,
                    "textContent": text_content[:500] if text_content else "",
                    "partTitle": part_title,
                    "sourceUrl": source_url,
                })
            out["total"] = len(out["list"]) if out["list"] else total
        except requests.exceptions.Timeout:
            logger.warning("药典搜索 API 超时")
            raise ValueError("官方数据源暂时无法连接，请稍后再试。")
        except Exception as e:
            logger.exception(f"药典搜索异常: {e}")
            raise ValueError("药典搜索失败，请检查网络或稍后再试。")
        return out

    @classmethod
    def get_detail(cls, entry_id: int) -> Dict[str, Any]:
        """
        获取单条药品完整正文。
        返回 { entryId, title, htmlContent, bookId, sourceUrl }，以及 cleaned 文本供 LLM 使用。
        """
        try:
            url = f"{BASE_URL}/front-api/entry/{entry_id}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
                "Referer": f"{BASE_URL}/",
            }
            resp = requests.get(url, headers=headers, timeout=DETAIL_TIMEOUT)
            if resp.status_code != 200:
                raise ValueError("药典详情接口不可用")
            data = resp.json()
            if data.get("code") != 200:
                raise ValueError(data.get("msg") or "获取详情失败")
            d = data.get("data") or {}
            entry_id = d.get("entryId") or entry_id
            book_id = d.get("bookId", 1)
            title = (d.get("title") or "").strip()
            html_content = d.get("htmlContent") or d.get("content") or ""
            source_url = generate_official_link(book_id, entry_id)
            cleaned = clean_html_to_markdown(html_content)
            return {
                "entryId": entry_id,
                "title": title,
                "htmlContent": html_content,
                "bookId": book_id,
                "sourceUrl": source_url,
                "cleaned": cleaned,
            }
        except requests.exceptions.Timeout:
            raise ValueError("官方数据源暂时无法连接，请稍后再试。")
        except ValueError:
            raise
        except Exception as e:
            logger.exception(f"药典详情异常: {e}")
            raise ValueError("获取药典详情失败。")


pharmacopoeia_service = PharmacopoeiaService()
