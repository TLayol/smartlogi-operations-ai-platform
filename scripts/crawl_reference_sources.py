# -*- coding: utf-8 -*-
"""
Polite Full-Length Public Reference Crawler for Logistics Operations Platform.
Fetches openly accessible Vietnamese policy, terms, FAQ, truck pricing/surcharge,
and warehousing pages from public websites as FULL-LENGTH reference corpus material
(zero truncation of cleaned article body).

Ethical & Security Rules:
- Uses standard HTTP GET with polite delay (0.6s) and timeout (20s).
- NEVER bypasses CAPTCHA, Cloudflare challenges, paywalls, or authentication walls.
- Logs blocked/protected/SPA URLs transparently in crawl_summary.json.
"""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional

import httpx

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_OUT_DIR = ROOT_DIR / "data" / "raw_crawled_references"
RAW_OUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "SmartLogiAcademicResearchBot/1.0 (+educational SRS reference collection)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
}

CHALLENGE_MARKERS = (
    "cf-browser-verification",
    "challenge-platform",
    "just a moment...",
    "turnstile",
    "hcaptcha",
    "attention required! | cloudflare",
    "verify you are human",
)

# Public open endpoints across the 3 SRS domains + transparent SPA/protected audit entries
TARGET_SOURCES = [
    # 1. Freight, Privacy, Terms, FAQ & Truck Surcharges (Open HTTP 200 sources)
    {
        "id": "lalamove_privacy",
        "domain_group": "FREIGHT_AND_PRIVACY",
        "srs_mapping": ["POL-COM-001", "POL-PUB-001"],
        "provider": "Lalamove Vietnam",
        "url": "https://www.lalamove.com/vi-vn/privacy-policy",
        "start_marker": "Chính Sách Quyền Riêng Tư",
        "end_markers": [],
    },
    {
        "id": "lalamove_terms",
        "domain_group": "FREIGHT_AND_PRIVACY",
        "srs_mapping": ["POL-SAL-001", "POL-TRN-001", "POL-SAL-002"],
        "provider": "Lalamove Vietnam",
        "url": "https://www.lalamove.com/vi-vn/terms-and-conditions",
        "start_marker": "1. Dịch Vụ Của Chúng Tôi",
        "end_markers": ["1. Tham gia Chương Trình"],
    },
    {
        "id": "lalamove_faq",
        "domain_group": "FREIGHT_AND_PRIVACY",
        "srs_mapping": ["FAQ-PUB-001", "FAQ-TRN-001"],
        "provider": "Lalamove Vietnam",
        "url": "https://www.lalamove.com/vi-vn/faq",
        "start_marker": "Các câu hỏi thường gặp",
        "end_markers": ["Đăng ký Đối tác Tài xế ngay!"],
    },
    {
        "id": "lalamove_pricing_truck",
        "domain_group": "FREIGHT_TRUCK_SURCHARGE",
        "srs_mapping": ["POL-TRN-001", "SAL-08", "GUIDE-PUB-001"],
        "provider": "Lalamove Vietnam",
        "url": "https://www.lalamove.com/vi-vn/all-vehicle-pricing-detail",
        "start_marker": "Bảng giá Giao hàng",
        "end_markers": ["Di Chuyển:", "Bạn đã sẵn sàng đặt xe?"],
    },
    {
        "id": "ahamove_truck_handbook",
        "domain_group": "FREIGHT_TRUCK_SURCHARGE",
        "srs_mapping": ["POL-TRN-001", "SOP-TRN-001", "SAL-08"],
        "provider": "Ahamove",
        "url": "https://www.ahamove.com/xe-taivan-so-tay-truc-tuyen-danh-cho-doi-tac-ahamove",
        "start_marker": "[XE TẢI/VAN]",
        "end_markers": [],
    },
    {
        "id": "ahamove_boc_xep",
        "domain_group": "FREIGHT_TRUCK_SURCHARGE",
        "srs_mapping": ["POL-TRN-001", "SAL-08"],
        "provider": "Ahamove (Quy định bốc xếp xe tải)",
        "url": "https://ahamove.com/dich-vu-boc-xep-ahamove",
        "start_marker": "",
        "end_markers": [],
    },
    {
        "id": "ahamove_surcharges",
        "domain_group": "FREIGHT_TRUCK_SURCHARGE",
        "srs_mapping": ["POL-SAL-002", "POL-TRN-001", "SAL-08"],
        "provider": "Ahamove (Quy định phí phát sinh xe tải)",
        "url": "https://ahamove.com/dich-vu-xe-tai-ra-mat-tinh-nang-moi-gui-yeu-cau-phi-phat-sinh",
        "start_marker": "",
        "end_markers": [],
    },
    {
        "id": "ahamove_truck_pricing",
        "domain_group": "FREIGHT_TRUCK_SURCHARGE",
        "srs_mapping": ["POL-TRN-001", "GUIDE-PUB-001"],
        "provider": "Ahamove (Thông tin xe tải/van)",
        "url": "https://ahamove.com/thong-tin-bang-gia-chiet-khau-cua-dich-vu-xe-ba-gac-ban-tai-xe-tai-tai-van",
        "start_marker": "",
        "end_markers": [],
    },
    # 2. Warehousing & Short-Term Storage (WHS-01..06, POL-WHS-001)
    {
        "id": "sec_warehouse_services",
        "domain_group": "WAREHOUSE",
        "srs_mapping": ["POL-WHS-001", "SOP-WHS-001", "GUIDE-PUB-001"],
        "provider": "SEC Warehouse",
        "url": "https://sec-warehouse.vn/dich-vu-cho-thue-kho",
        "start_marker": "DỊCH VỤ NỔI BẬT",
        "end_markers": ["TIN TỨC VÀ KINH NGHIỆM", "Go to Top"],
    },
    {
        "id": "sec_warehouse_pricing",
        "domain_group": "WAREHOUSE",
        "srs_mapping": ["GUIDE-PUB-001", "POL-WHS-001", "POL-SAL-001"],
        "provider": "SEC Warehouse",
        "url": "https://sec-warehouse.vn/bang-gia-cho-thue-kho",
        "start_marker": "Bảng Giá Cho Thuê Kho",
        "end_markers": ["Bạn cần tư vấn thêm", "Recent Articles", "Go to Top"],
    },
    {
        "id": "sec_warehouse_tips",
        "domain_group": "WAREHOUSE",
        "srs_mapping": ["POL-WHS-001", "FAQ-WHS-001"],
        "provider": "SEC Warehouse (Quy chuẩn & Kinh nghiệm lưu kho)",
        "url": "https://sec-warehouse.vn/meo-hay-nen-biet-khi-luu-kho-hang-hoa.html",
        "start_marker": "Mẹo hay",
        "end_markers": ["Bài viết liên quan", "Recent Articles", "Go to Top"],
    },
    # 3. Transparent check of SPA / Protected domains (never bypass!)
    {
        "id": "viettelpost_privacy_spa",
        "domain_group": "FREIGHT_AND_PRIVACY",
        "srs_mapping": ["POL-COM-001"],
        "provider": "Viettel Post",
        "url": "https://viettelpost.com.vn/chinh-sach-bao-mat/",
        "start_marker": "",
        "end_markers": [],
    },
    {
        "id": "ghn_terms_protected",
        "domain_group": "FREIGHT_AND_PRIVACY",
        "srs_mapping": ["POL-TRN-001"],
        "provider": "Giao Hang Nhanh (GHN)",
        "url": "https://ghn.vn/pages/dieu-khoan-su-dung",
        "start_marker": "",
        "end_markers": [],
    },
    {
        "id": "mioto_policies_spa",
        "domain_group": "VEHICLE_RENTAL",
        "srs_mapping": ["POL-RNT-001"],
        "provider": "Mioto",
        "url": "https://www.mioto.vn/policies",
        "start_marker": "",
        "end_markers": [],
    },
]


class StructuredBlockExtractor(HTMLParser):
    SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe", "nav", "footer", "header"}
    BLOCK_TAGS = {"h1", "h2", "h3", "h4", "h5", "p", "li", "tr", "dt", "dd"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self._stack: list[str] = []
        self._cur_tag = "p"
        self._buf: list[str] = []
        self.blocks: list[dict[str, str]] = []

    def _flush(self) -> None:
        raw = " ".join(self._buf)
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r" ?\| ?", " | ", raw).strip(" |")
        if raw and len(raw) >= 2:
            self.blocks.append({"tag": self._cur_tag, "text": raw})
        self._buf = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if t == "title":
            self._in_title = True
            return
        if self._skip_depth > 0:
            return
        if t in self.BLOCK_TAGS:
            self._flush()
            self._cur_tag = t
            self._stack.append(t)
        elif t in ("td", "th"):
            if self._buf and self._buf[-1] != "|":
                self._buf.append("|")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "title":
            self._in_title = False
            return
        if self._skip_depth > 0:
            return
        if t in self.BLOCK_TAGS:
            self._flush()
            if self._stack and self._stack[-1] == t:
                self._stack.pop()
            self._cur_tag = self._stack[-1] if self._stack else "p"

    def handle_data(self, data: str) -> None:
        cleaned = re.sub(r"\s+", " ", data).strip()
        if not cleaned:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        elif self._skip_depth == 0:
            self._buf.append(cleaned)

    def finish(self) -> None:
        self._flush()


def is_bot_challenge(status_code: int, html: str) -> bool:
    low = html.lower()
    if status_code in (403, 429, 503):
        return True
    return any(m in low for m in CHALLENGE_MARKERS)


def slice_clean_body(
    blocks: list[dict[str, str]],
    start_marker: str,
    end_markers: list[str],
) -> list[dict[str, str]]:
    start_idx = 0
    if start_marker:
        sm_low = start_marker.lower()
        for i, b in enumerate(blocks):
            if sm_low in b["text"].lower():
                start_idx = i
                break

    sliced = blocks[start_idx:]

    if end_markers:
        em_lows = [m.lower() for m in end_markers]
        for i, b in enumerate(sliced):
            txt_low = b["text"].lower()
            if i > 0 and any(m in txt_low for m in em_lows):
                sliced = sliced[:i]
                break

    # Remove residual global banner noise if start_marker was empty
    noise_prefixes = (
        "select location",
        "asia bangladesh",
        "covid-19",
        "entregando cuidado na covid-19",
        "skip to content",
    )
    cleaned: list[dict[str, str]] = []
    for b in sliced:
        tlow = b["text"].lower()
        if any(tlow.startswith(p) for p in noise_prefixes):
            continue
        cleaned.append(b)
    return cleaned


def blocks_to_markdown(blocks: list[dict[str, str]]) -> str:
    lines: list[str] = []
    for b in blocks:
        tag = b["tag"]
        txt = b["text"]
        if tag == "h1":
            lines.append(f"\n# {txt}\n")
        elif tag == "h2":
            lines.append(f"\n## {txt}\n")
        elif tag == "h3":
            lines.append(f"\n### {txt}\n")
        elif tag in ("h4", "h5"):
            lines.append(f"\n#### {txt}\n")
        elif tag == "li":
            lines.append(f"- {txt}")
        elif tag == "tr":
            lines.append(f"| {txt} |")
        else:
            lines.append(txt)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def crawl_all() -> dict:
    # Remove known bad/stale file from earlier run if present
    stale = RAW_OUT_DIR / "luatvietnam_handover_form.json"
    if stale.exists():
        stale.unlink()

    report = {
        "crawled_at": datetime.now(timezone.utc).isoformat(),
        "total_targets": len(TARGET_SOURCES),
        "succeeded": 0,
        "blocked_or_failed": 0,
        "results": [],
    }

    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=20.0) as client:
        for src in TARGET_SOURCES:
            sid = src["id"]
            url = src["url"]
            entry = {
                "id": sid,
                "provider": src["provider"],
                "domain_group": src["domain_group"],
                "srs_mapping": src["srs_mapping"],
                "url": url,
                "final_url": url,
                "status_code": None,
                "outcome": "UNKNOWN",
                "title": "",
                "block_count": 0,
                "char_count": 0,
                "saved_file": None,
                "note": "",
            }
            try:
                resp = client.get(url)
                entry["status_code"] = resp.status_code
                entry["final_url"] = str(resp.url)
                html = resp.text or ""

                if is_bot_challenge(resp.status_code, html):
                    entry["outcome"] = "BLOCKED_OR_CHALLENGE"
                    entry["note"] = f"HTTP {resp.status_code} hoặc gặp anti-bot/Cloudflare — tôn trọng và dừng không vượt rào."
                    report["blocked_or_failed"] += 1
                elif resp.status_code != 200:
                    entry["outcome"] = "HTTP_ERROR"
                    entry["note"] = f"HTTP {resp.status_code}"
                    report["blocked_or_failed"] += 1
                else:
                    parser = StructuredBlockExtractor()
                    parser.feed(html)
                    parser.finish()
                    title = " ".join(parser.title_parts).strip()
                    clean_blocks = slice_clean_body(
                        parser.blocks,
                        src.get("start_marker", ""),
                        src.get("end_markers", []),
                    )
                    full_md = blocks_to_markdown(clean_blocks)
                    entry["title"] = title
                    entry["block_count"] = len(clean_blocks)
                    entry["char_count"] = len(full_md)

                    if len(full_md) < 250:
                        entry["outcome"] = "SPA_JS_RENDERED_OR_EMPTY"
                        entry["note"] = "Trang render bằng JavaScript (SPA) hoặc nội dung HTML tĩnh ngắn."
                        report["blocked_or_failed"] += 1
                    else:
                        out_file = RAW_OUT_DIR / f"{sid}.json"
                        payload = {
                            "id": sid,
                            "provider": src["provider"],
                            "domain_group": src["domain_group"],
                            "srs_mapping": src["srs_mapping"],
                            "source_url": str(resp.url),
                            "crawled_at": report["crawled_at"],
                            "title": title,
                            "block_count": len(clean_blocks),
                            "char_count": len(full_md),
                            "structured_blocks": clean_blocks,
                            "full_markdown": full_md,
                        }
                        out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
                        entry["outcome"] = "SUCCESS"
                        entry["saved_file"] = str(out_file)
                        report["succeeded"] += 1
            except Exception as exc:
                entry["outcome"] = "NETWORK_ERROR"
                entry["note"] = str(exc)[:200]
                report["blocked_or_failed"] += 1

            report["results"].append(entry)
            print(
                f"[{entry['outcome']:<24}] {sid:<24} | HTTP={str(entry['status_code']):<4} | "
                f"blocks={entry['block_count']:>4} | chars={entry['char_count']:>7} | {url}"
            )
            time.sleep(0.6)

    summary_path = RAW_OUT_DIR / "crawl_summary.json"
    summary_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDone! Succeeded: {report['succeeded']}/{report['total_targets']} -> {summary_path}")
    return report


if __name__ == "__main__":
    crawl_all()
