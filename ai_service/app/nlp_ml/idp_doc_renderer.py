"""Realistic Vietnamese logistics document generator for IDP training, eval, and demo uploads.

Produces authentic multi-section business documents (Payment Receipts, POD Delivery Minutes,
Vehicle Rental Handovers, and Warehouse Slips) with:
- Header, tax ID, form code, 2-column metadata grid, bordered line-item tables, VAT & grand total,
  Vietnamese amount-in-words, signature blocks, and rubber stamp overlays.
- ZERO machine-cheat prefixes such as `DOC_TYPE:` or raw `ORDER_CODE:`/`AMOUNT_VND:` dumps.
- Diverse media outputs: digital vector PDFs (`reportlab`), image-only scanned PDFs (`fitz`),
  and clean or camera-degraded PNG/JPG images (`PIL` + `numpy`).
"""
from __future__ import annotations

import io
import math
import os
import random
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas

_FONT_INIT_DONE = False
_RL_REG = "Helvetica"
_RL_BOLD = "Helvetica-Bold"
_RL_ITALIC = "Helvetica-Oblique"

_WIN_FONT_CANDIDATES = {
    "regular": [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ],
    "bold": [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ],
    "italic": [
        r"C:\Windows\Fonts\ariali.ttf",
        r"C:\Windows\Fonts\timesi.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
    ],
}


def _find_font_path(kind: str) -> str | None:
    for p in _WIN_FONT_CANDIDATES.get(kind, []):
        if os.path.exists(p):
            return p
    return None


def _ensure_rl_fonts() -> tuple[str, str, str]:
    global _FONT_INIT_DONE, _RL_REG, _RL_BOLD, _RL_ITALIC
    if _FONT_INIT_DONE:
        return _RL_REG, _RL_BOLD, _RL_ITALIC
    reg = _find_font_path("regular")
    bold = _find_font_path("bold") or reg
    ital = _find_font_path("italic") or reg
    try:
        if reg:
            pdfmetrics.registerFont(TTFont("SL-Arial", reg))
            _RL_REG = "SL-Arial"
        if bold:
            pdfmetrics.registerFont(TTFont("SL-Arial-Bold", bold))
            _RL_BOLD = "SL-Arial-Bold"
        if ital:
            pdfmetrics.registerFont(TTFont("SL-Arial-Italic", ital))
            _RL_ITALIC = "SL-Arial-Italic"
    except Exception:
        pass
    _FONT_INIT_DONE = True
    return _RL_REG, _RL_BOLD, _RL_ITALIC


def _load_pil_font(size: int, kind: str = "regular") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = _find_font_path(kind) or _find_font_path("regular")
    if p:
        try:
            return ImageFont.truetype(p, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


_VI_DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _read_three_digits(num: int, full_hundreds: bool = False) -> str:
    h, rem = divmod(num, 100)
    t, u = divmod(rem, 10)
    parts: list[str] = []
    if h > 0 or full_hundreds:
        parts.append(f"{_VI_DIGITS[h]} trăm")
        if t == 0 and u > 0:
            parts.append("lẻ")
    if t > 1:
        parts.append(f"{_VI_DIGITS[t]} mươi")
        if u == 1:
            parts.append("mốt")
        elif u == 5:
            parts.append("lăm")
        elif u > 0:
            parts.append(_VI_DIGITS[u])
    elif t == 1:
        parts.append("mười")
        if u == 5:
            parts.append("lăm")
        elif u > 0:
            parts.append(_VI_DIGITS[u])
    elif t == 0 and u > 0:
        parts.append(_VI_DIGITS[u])
    return " ".join(parts)


def vnd_to_vietnamese_words(amount: int) -> str:
    """Convert positive VND integer to formal Vietnamese financial wording."""
    if amount <= 0:
        return "Không đồng"
    scales = ["", "nghìn", "triệu", "tỷ"]
    groups: list[int] = []
    n = int(amount)
    while n > 0:
        groups.append(n % 1000)
        n //= 1000
    out_parts: list[str] = []
    for idx in range(len(groups) - 1, -1, -1):
        val = groups[idx]
        if val == 0:
            continue
        full_h = idx < len(groups) - 1
        chunk_txt = _read_three_digits(val, full_hundreds=full_h)
        sc = scales[idx] if idx < len(scales) else ""
        out_parts.append(f"{chunk_txt} {sc}".strip())
    sentence = " ".join(out_parts).strip()
    return sentence[:1].upper() + sentence[1:] + " đồng chẵn"


def format_vnd(amount: int, style: int = 0) -> str:
    """Format VND amount using real Vietnamese receipt punctuation variants."""
    dot_fmt = f"{int(amount):,}".replace(",", ".")
    comma_fmt = f"{int(amount):,}"
    if style % 3 == 0:
        return f"{dot_fmt} VNĐ"
    if style % 3 == 1:
        return f"{comma_fmt} đ"
    return f"{dot_fmt} đồng"


def format_date_variant(ddmmyyyy: str, style: int = 0) -> str:
    """Format DD/MM/YYYY date into natural Vietnamese paperwork variants."""
    dd, mm, yyyy = ddmmyyyy.split("/")
    s = style % 3
    if s == 0:
        return f"{dd}/{mm}/{yyyy}"
    if s == 1:
        return f"{dd}-{mm}-{yyyy}"
    return f"Ngày {dd} tháng {mm} năm {yyyy}"


@dataclass
class IdpDocumentContent:
    doc_type: str
    layout_variant: int
    company_name: str
    company_branch: str
    company_mst: str
    company_address: str
    company_hotline: str
    form_code: str
    doc_serial: str
    title: str
    subtitle: str
    date_display: str
    order_code: str
    meta_left: list[tuple[str, str]] = field(default_factory=list)
    meta_right: list[tuple[str, str]] = field(default_factory=list)
    table_headers: list[str] = field(default_factory=list)
    table_col_widths_frac: list[float] = field(default_factory=list)
    table_aligns: list[str] = field(default_factory=list)
    table_rows: list[list[str]] = field(default_factory=list)
    summary_rows: list[tuple[str, str, bool]] = field(default_factory=list)
    amount_words: str = ""
    notes: list[str] = field(default_factory=list)
    signatures: list[tuple[str, str]] = field(default_factory=list)
    stamp_text: str = "ĐÃ XÁC NHẬN"
    stamp_color: str = "red"


_CUSTOMERS = [
    ("Công ty TNHH Thiết Bị Điện Minh Long", "0107428190", "Lô B2, KCN Thăng Long, Đông Anh, Hà Nội", "Nguyễn Tiến Dũng"),
    ("Công ty CP Thực Phẩm Sạch Bảo An", "0312894511", "Số 45 Nguyễn Văn Linh, Long Biên, Hà Nội", "Trần Thu Trang"),
    ("Công ty TNHH Nội Thất Gỗ Việt", "0109182734", "KCN Quang Minh, Mê Linh, Hà Nội", "Lê Văn Đức"),
    ("Công ty TNHH Dược Phẩm Trường Thịnh", "0106551298", "Cụm CN Từ Liêm, Nam Từ Liêm, Hà Nội", "Phạm Lan Hương"),
    ("Công ty CP Cơ Khí Chính Xác Bắc Bộ", "2300891422", "KCN VSIP Bắc Ninh, Từ Sơn, Bắc Ninh", "Hoàng Đức Anh"),
    ("Công ty TNHH Thương Mại Phương Đông", "0108112233", "Số 188 Giải Phóng, Hoàng Mai, Hà Nội", "Đặng Ngọc Ánh"),
    ("Công ty CP Vật Tư Xây Dựng An Phát", "0105998812", "KCN Phố Nối A, Văn Lâm, Hưng Yên", "Vũ Quốc Hưng"),
    ("Công ty TNHH Bao Bì Công Nghiệp Tân Tiến", "0201447788", "KCN Đình Vũ, Hải An, Hải Phòng", "Bùi Minh Khang"),
]

_ROUTES = [
    ("Kho Tổng Hà Nội (Đông Anh)", "KCN VSIP, Từ Sơn, Bắc Ninh"),
    ("Kho Long Biên, Hà Nội", "Cảng Đình Vũ, Hải Phòng"),
    ("Cụm CN Nam Từ Liêm, Hà Nội", "KCN Phố Nối A, Hưng Yên"),
    ("Kho Quang Minh, Mê Linh, Hà Nội", "KCN Khai Quang, Vĩnh Yên"),
]

_DRIVERS = [
    "Nguyễn Văn Hùng",
    "Trần Đức Mạnh",
    "Phạm Quang Huy",
    "Lê Hoàng Minh",
]

_SIGNERS = [
    ("Nguyễn Thị Minh Anh", "Trần Quốc Bảo", "Lê Thu Hương"),
    ("Phạm Minh Tuấn", "Hoàng Văn Long", "Đỗ Hải Yến"),
]


def build_realistic_document_content(
    *,
    doc_type: str,
    order_code: str,
    date_ddmmyyyy: str,
    plate: str,
    qty: int,
    unit: str,
    amount_vnd: int,
    km_index: int,
    ref_code: str,
    customer_idx: int = 0,
    variant_idx: int = 0,
    missing_qty: bool = False,
    discrepancy_note: str | None = None,
    payment_method: str = "BANK_TRANSFER",
) -> IdpDocumentContent:
    """Create a realistic Vietnamese logistics document content model with exact math."""
    cust_name, cust_mst, cust_addr, cust_rep = _CUSTOMERS[customer_idx % len(_CUSTOMERS)]
    route_from, route_to = _ROUTES[variant_idx % len(_ROUTES)]
    driver = _DRIVERS[variant_idx % len(_DRIVERS)]
    acc_name, dir_name, wh_name = _SIGNERS[variant_idx % len(_SIGNERS)]

    company_name = "CÔNG TY CỔ PHẦN LOGISTICS THÔNG MINH SMARTLOGI"
    company_branch = (
        "Trung Tâm Điều Phối Vận Tải & Kho Vận Miền Bắc"
        if variant_idx % 2 == 0
        else "Chi Nhánh Vận Tải & Đội Xe Tự Lái Hà Nội"
    )
    company_mst = "0108945123" if variant_idx % 2 == 0 else "0108945123-002"
    company_addr = "Lô CN-04, Khu Công Nghiệp Thăng Long, Đông Anh, Hà Nội"
    company_hotline = "1900 6868 - (024) 3881 2026"
    date_disp = format_date_variant(date_ddmmyyyy, style=variant_idx)

    total_int = int(amount_vnd)
    # Keep unit pricing integer-exact and realistic
    qty_eff = max(1, int(qty))
    qty_str = "" if missing_qty else str(qty_eff)

    pm_vi = (
        "Chuyển khoản ngân hàng (Techcombank - 19038812026)"
        if payment_method == "BANK_TRANSFER"
        else "Tiền mặt tại quầy kế toán"
    )

    if doc_type == "PAYMENT_RECEIPT":
        is_voucher = (variant_idx % 2 == 1)
        form_code = "Mẫu số: 01-TT (TT200)" if not is_voucher else "Mẫu số: GBC-02/SL"
        title = "PHIẾU THU KIÊM BIÊN LAI THANH TOÁN" if not is_voucher else "GIẤY BÁO CÓ & XÁC NHẬN THANH TOÁN"
        subtitle = f"Ngày lập chứng từ: {date_disp}"
        serial = ref_code
        # Break total_int cleanly into pre-tax / surcharge + total so all lines sum cleanly
        main_fee = (total_int * 8) // 10
        main_fee = (main_fee // 1000) * 1000
        aux_fee = total_int - main_fee
        table_headers = ["STT", "Nội dung khoản thu / Dịch vụ", "ĐVT", "SL", "Thành tiền (VNĐ)"]
        col_frac = [0.07, 0.49, 0.10, 0.11, 0.23]
        aligns = ["C", "L", "C", "R", "R"]
        rows = [
            ["1", f"Cước vận chuyển & dịch vụ đơn hàng {order_code}", unit, qty_str or "___", f"{main_fee:,}".replace(",", ".")],
            ["2", "Phụ phí bốc xếp, cầu đường & quản lý chứng từ", "Gói", "1", f"{aux_fee:,}".replace(",", ".")],
        ]
        summary_rows = [
            ("Cộng tiền dịch vụ trước thuế / phụ phí:", format_vnd(total_int, 0), False),
            ("TỔNG SỐ TIỀN ĐÃ THANH TOÁN:", format_vnd(total_int, variant_idx), True),
        ]
        meta_left = [
            ("Đơn vị nộp tiền:", cust_name),
            ("Mã số thuế:", cust_mst),
            ("Địa chỉ:", cust_addr),
        ]
        meta_right = [
            ("Số phiếu / Mã GD:", serial),
            ("Đơn hàng tham chiếu:", order_code),
            ("Phương tiện liên quan:", plate),
            ("Hình thức thanh toán:", pm_vi),
        ]
        notes = [
            f"Lý do nộp: Thanh toán chi phí dịch vụ logistics theo đơn {order_code}.",
            "Chứng từ có giá trị đối soát công nợ và lưu trữ điện tử trên hệ thống SmartLogi.",
        ]
        sigs = [("Người nộp tiền", cust_rep), ("Kế toán thanh toán", acc_name), ("Giám đốc / Thủ quỹ", dir_name)]
        stamp_text, stamp_color = "ĐÃ THU ĐỦ TIỀN", "red"

    elif doc_type == "POD_DELIVERY":
        is_alt = (variant_idx % 2 == 1)
        form_code = "Ký hiệu: SL-POD/26"
        title = "BIÊN BẢN GIAO NHẬN HÀNG HÓA (POD)" if not is_alt else "PHIẾU XÁC NHẬN HOÀN TẤT VẬN CHUYỂN"
        subtitle = f"Ngày giao hàng thực tế: {date_disp}"
        serial = f"POD-{ref_code.split('-')[-1]}"
        weight_kg = qty_eff * 25 if not missing_qty else 0
        unit_price = total_int // qty_eff if not missing_qty else 0
        # Ensure sum equals total_int with remainder line if needed
        line1_total = unit_price * qty_eff if not missing_qty else total_int
        rem_fee = total_int - line1_total
        table_headers = ["STT", "Tên hàng hóa / Quy cách", "ĐVT", "SL đơn", "Thực giao", "KL (kg)", "Tình trạng / Cước"]
        col_frac = [0.06, 0.34, 0.09, 0.10, 0.11, 0.10, 0.20]
        aligns = ["C", "L", "C", "R", "R", "R", "R"]
        rows = [
            [
                "1",
                f"Kiện hàng thương mại tiêu chuẩn ({order_code[-4:]})",
                unit,
                qty_str or "___",
                qty_str or "___",
                str(weight_kg) if not missing_qty else "___",
                f"{line1_total:,}".replace(",", "."),
            ],
        ]
        if rem_fee > 0 and not missing_qty:
            rows.append(["2", "Phí giao nhận chặng cuối & niêm phong", "Chuyến", "1", "1", "-", f"{rem_fee:,}".replace(",", ".")])
        summary_rows = [
            ("Tổng số lượng thực giao:", f"{qty_str} {unit}".strip() if not missing_qty else "Chưa kiểm đếm", False),
            ("Tổng giá trị cước / đối soát:", format_vnd(total_int, variant_idx), True),
        ]
        meta_left = [
            ("Đơn vị nhận hàng:", cust_name),
            ("Điểm lấy hàng:", route_from),
            ("Điểm giao hàng (POD):", route_to),
        ]
        meta_right = [
            ("Số biên bản POD:", serial),
            ("Mã đơn vận tải:", order_code),
            ("Biển kiểm soát xe:", plate),
            ("Tài xế phụ trách:", driver),
        ]
        notes = [
            discrepancy_note or "Hàng hóa đã được giao nguyên đai, nguyên kiện, đúng niêm phong tại kho nhận.",
            f"Phương thức quyết toán cước: {pm_vi}.",
        ]
        sigs = [("Người giao hàng (Tài xế)", driver), ("Đại diện bên nhận", cust_rep), ("Điều phối vận tải", acc_name)]
        stamp_text, stamp_color = "ĐÃ GIAO HÀNG", "blue"

    elif doc_type == "RENTAL_HANDOVER":
        form_code = "Ký hiệu: SL-FLEET/26"
        title = "BIÊN BẢN BÀN GIAO XE Ô TÔ TỰ LÁI"
        subtitle = f"Thời điểm bàn giao: {date_disp} · 08:30"
        serial = f"BGX-{ref_code.split('-')[-1]}"
        rental_fee = (total_int * 7) // 10
        rental_fee = (rental_fee // 1000) * 1000
        deposit_or_ins = total_int - rental_fee
        table_headers = ["STT", "Hạng mục bàn giao & Chi phí dự kiến", "ĐVT", "SL", "Đơn giá", "Thành tiền"]
        col_frac = [0.06, 0.39, 0.09, 0.09, 0.17, 0.20]
        aligns = ["C", "L", "C", "R", "R", "R"]
        up_str = f"{(rental_fee // qty_eff):,}".replace(",", ".") if not missing_qty else "___"
        rows = [
            ["1", f"Thuê xe vận tải tự lái BKS {plate}", "Ngày", qty_str or "___", up_str, f"{rental_fee:,}".replace(",", ".")],
            ["2", "Bảo hiểm thân vỏ & ký quỹ cầu đường", "Gói", "1", f"{deposit_or_ins:,}".replace(",", "."), f"{deposit_or_ins:,}".replace(",", ".")],
        ]
        summary_rows = [
            ("Chỉ số công-tơ-mét (ODO lúc giao):", f"{km_index:,}".replace(",", ".") + " km  ·  Nhiên liệu: 8/8 (Đầy bình)", False),
            ("TỔNG GIÁ TRỊ HỢP ĐỒNG BÀN GIAO:", format_vnd(total_int, variant_idx), True),
        ]
        meta_left = [
            ("Bên thuê phương tiện:", cust_name),
            ("Mã số thuế:", cust_mst),
            ("Địa chỉ liên hệ:", cust_addr),
        ]
        meta_right = [
            ("Số biên bản bàn giao:", serial),
            ("Mã hợp đồng / Đơn thuê:", order_code),
            ("Biển số xe (BKS):", plate),
            ("Hình thức đặt cọc:", pm_vi),
        ]
        notes = [
            f"Giấy tờ kèm theo: Bản sao công chứng Đăng kiểm, Bảo hiểm TNDS, Chìa khóa chính & Lốp dự phòng.",
            f"Xác nhận tình trạng ngoại thất xe bình thường tại chỉ số ODO {km_index:,} km.".replace(",", "."),
        ]
        sigs = [("Đại diện Bên cho thuê", dir_name), ("Đại diện Bên thuê xe", cust_rep), ("Kiểm tra kỹ thuật", driver)]
        stamp_text, stamp_color = "ĐÃ BÀN GIAO XE", "red"

    else:  # WAREHOUSE_SLIP
        is_export = (variant_idx % 2 == 1)
        form_code = "Mẫu số: 02-VT (TT200)"
        title = "PHIẾU XUẤT KHO TRUNG CHUYỂN" if is_export else "PHIẾU NHẬP KHO TRUNG CHUYỂN"
        subtitle = f"Ngày hạch toán kho: {date_disp}"
        serial = f"{'PXK' if is_export else 'PNK'}-{ref_code.split('-')[-1]}"
        weight_kg = qty_eff * 25 if not missing_qty else 0
        unit_cost = total_int // qty_eff if not missing_qty else 0
        line1_val = unit_cost * qty_eff if not missing_qty else total_int
        handle_fee = total_int - line1_val
        table_headers = ["STT", "Mã SKU / Tên vật tư hàng hóa", "ĐVT", "SL chứng từ", "Thực tế", "KL (kg)", "Giá trị (VNĐ)"]
        col_frac = [0.06, 0.36, 0.09, 0.11, 0.10, 0.10, 0.18]
        aligns = ["C", "L", "C", "R", "R", "R", "R"]
        rows = [
            [
                "1",
                f"SKU-LOG-{order_code[-4:]} · Hàng đóng kiện lưu kho",
                unit,
                qty_str or "___",
                qty_str or "___",
                str(weight_kg) if not missing_qty else "___",
                f"{line1_val:,}".replace(",", "."),
            ],
        ]
        if handle_fee > 0 and not missing_qty:
            rows.append(["2", "Phí nâng hạ, dán tem & xếp pallet", "Lô", "1", "1", "-", f"{handle_fee:,}".replace(",", ".")])
        summary_rows = [
            ("Tổng số lượng kiểm đếm thực tế:", f"{qty_str} {unit}".strip() if not missing_qty else "Thiếu số lượng kiểm đếm", False),
            ("TỔNG GIÁ TRỊ CHỨNG TỪ KHO:", format_vnd(total_int, variant_idx), True),
        ]
        meta_left = [
            ("Chủ hàng / Đơn vị gửi:", cust_name),
            ("Kho lưu trữ:", "Kho A - Trung Chuyển Long Biên (Hà Nội)"),
            ("Khu vực / Ô kệ:", "Khu B2 · Kệ K04-12"),
        ]
        meta_right = [
            ("Số phiếu kho:", serial),
            ("Theo lệnh / Mã đơn:", order_code),
            ("Xe vận chuyển BKS:", plate),
            ("Hình thức quyết toán:", pm_vi),
        ]
        notes = [
            discrepancy_note or "Thủ kho đã kiểm tra số lượng, quy cách đóng gói và trọng lượng thực tế trước khi nhập/xuất.",
            f"Chỉ số vận đơn tham chiếu: {ref_code}.",
        ]
        sigs = [("Người lập phiếu", acc_name), ("Người giao / nhận hàng", driver), ("Thủ kho trưởng", wh_name)]
        stamp_text, stamp_color = "ĐÃ KIỂM KHO", "blue"

    return IdpDocumentContent(
        doc_type=doc_type,
        layout_variant=variant_idx,
        company_name=company_name,
        company_branch=company_branch,
        company_mst=company_mst,
        company_address=company_addr,
        company_hotline=company_hotline,
        form_code=form_code,
        doc_serial=serial,
        title=title,
        subtitle=subtitle,
        date_display=date_disp,
        order_code=order_code,
        meta_left=meta_left,
        meta_right=meta_right,
        table_headers=table_headers,
        table_col_widths_frac=col_frac,
        table_aligns=aligns,
        table_rows=rows,
        summary_rows=summary_rows,
        amount_words=vnd_to_vietnamese_words(total_int),
        notes=notes,
        signatures=sigs,
        stamp_text=stamp_text,
        stamp_color=stamp_color,
    )


def _wrap_rl_text(text: str, font_name: str, font_size: float, max_width: float) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if pdfmetrics.stringWidth(cand, font_name, font_size) <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def render_digital_pdf(content: IdpDocumentContent, path: Path) -> None:
    """Render a native searchable vector A4 PDF with tables, signatures, and stamp."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f_reg, f_bold, f_ital = _ensure_rl_fonts()
    c = rl_canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    left, right = 38.0, w - 38.0
    cw = right - left
    y = h - 42.0

    # Top company banner + form code
    c.setFillColor(colors.HexColor("#18324a"))
    c.setFont(f_bold, 10.5)
    c.drawString(left, y, content.company_name)
    c.setFillColor(colors.HexColor("#475569"))
    c.setFont(f_reg, 8.2)
    c.drawRightString(right, y, content.form_code)
    y -= 13
    c.setFont(f_reg, 8.5)
    c.drawString(left, y, f"{content.company_branch}  ·  MST: {content.company_mst}")
    c.drawRightString(right, y, f"Số: {content.doc_serial}")
    y -= 12
    c.drawString(left, y, f"Địa chỉ: {content.company_address}  |  Hotline: {content.company_hotline}")
    y -= 8
    c.setStrokeColor(colors.HexColor("#18324a"))
    c.setLineWidth(1.4)
    c.line(left, y, right, y)
    y -= 26

    # Document Title & Date
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont(f_bold, 14.5)
    c.drawCentredString(w / 2.0, y, content.title)
    y -= 16
    c.setFont(f_ital, 9.5)
    c.setFillColor(colors.HexColor("#334155"))
    c.drawCentredString(w / 2.0, y, content.subtitle)
    y -= 20

    # 2-column Metadata Box
    box_rows = max(len(content.meta_left), len(content.meta_right))
    box_h = box_rows * 18 + 14
    mid_x = left + cw * 0.51
    c.setFillColor(colors.HexColor("#f8fafc"))
    c.setStrokeColor(colors.HexColor("#cbd5e1"))
    c.setLineWidth(0.75)
    c.rect(left, y - box_h, cw, box_h, stroke=1, fill=1)
    c.line(mid_x, y - box_h, mid_x, y)

    for col_items, x0, max_w in [
        (content.meta_left, left + 8, cw * 0.51 - 16),
        (content.meta_right, mid_x + 8, cw * 0.49 - 16),
    ]:
        yy = y - 16
        for lbl, val in col_items:
            c.setFillColor(colors.HexColor("#475569"))
            c.setFont(f_bold, 8.2)
            lw = pdfmetrics.stringWidth(lbl + " ", f_bold, 8.2)
            c.drawString(x0, yy, lbl)
            c.setFillColor(colors.HexColor("#0f172a"))
            c.setFont(f_reg, 8.4)
            avail = max(40.0, max_w - lw)
            val_lines = _wrap_rl_text(val, f_reg, 8.4, avail)
            c.drawString(x0 + lw, yy, val_lines[0])
            if len(val_lines) > 1:
                yy -= 10
                c.drawString(x0 + 8, yy, val_lines[1][:55])
            yy -= 17
    y -= box_h + 18

    # Line-item Table
    col_ws = [cw * f for f in content.table_col_widths_frac]
    row_h = 22.0
    # Header row
    c.setFillColor(colors.HexColor("#1e3a5f"))
    c.rect(left, y - row_h, cw, row_h, stroke=1, fill=1)
    c.setFillColor(colors.white)
    c.setFont(f_bold, 8.3)
    cx = left
    for i, hdr in enumerate(content.table_headers):
        al = content.table_aligns[i]
        pad = 5.0
        if al == "C":
            c.drawCentredString(cx + col_ws[i] / 2.0, y - 14.5, hdr)
        elif al == "R":
            c.drawRightString(cx + col_ws[i] - pad, y - 14.5, hdr)
        else:
            c.drawString(cx + pad, y - 14.5, hdr)
        cx += col_ws[i]
    y -= row_h

    # Data rows
    c.setLineWidth(0.6)
    c.setStrokeColor(colors.HexColor("#94a3b8"))
    for r_idx, row in enumerate(content.table_rows):
        wrapped_cells = [
            _wrap_rl_text(str(cell), f_reg, 8.4, col_ws[i] - 10) for i, cell in enumerate(row)
        ]
        max_lines = max(len(wc) for wc in wrapped_cells)
        this_h = max(row_h, max_lines * 11.5 + 10)
        c.setFillColor(colors.HexColor("#ffffff" if r_idx % 2 == 0 else "#f8fafc"))
        c.rect(left, y - this_h, cw, this_h, stroke=1, fill=1)
        cx = left
        for i, wlines in enumerate(wrapped_cells):
            if i > 0:
                c.line(cx, y - this_h, cx, y)
            c.setFillColor(colors.HexColor("#0f172a"))
            c.setFont(f_reg, 8.4)
            al = content.table_aligns[i]
            yy = y - 13.5
            for ln in wlines:
                if al == "C":
                    c.drawCentredString(cx + col_ws[i] / 2.0, yy, ln)
                elif al == "R":
                    c.drawRightString(cx + col_ws[i] - 5.0, yy, ln)
                else:
                    c.drawString(cx + 5.0, yy, ln)
                yy -= 11.5
            cx += col_ws[i]
        y -= this_h

    # Summary rows inside table footer
    for lbl, val, is_grand in content.summary_rows:
        sh = 21.0
        c.setFillColor(colors.HexColor("#eef2f6" if is_grand else "#f8fafc"))
        c.setStrokeColor(colors.HexColor("#94a3b8"))
        c.rect(left, y - sh, cw, sh, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#0f172a"))
        c.setFont(f_bold if is_grand else f_reg, 9.2 if is_grand else 8.5)
        c.drawString(left + 8, y - 14.0, lbl)
        c.drawRightString(right - 8, y - 14.0, val)
        y -= sh

    y -= 18
    c.setFillColor(colors.HexColor("#0f172a"))
    c.setFont(f_bold, 8.6)
    c.drawString(left, y, "Số tiền bằng chữ:")
    c.setFont(f_ital, 8.8)
    c.drawString(left + 92, y, content.amount_words)
    y -= 16

    for note in content.notes:
        c.setFillColor(colors.HexColor("#334155"))
        c.setFont(f_reg, 8.3)
        for ln in _wrap_rl_text(f"- {note}", f_reg, 8.3, cw - 8):
            c.drawString(left + 4, y, ln)
            y -= 12

    # Signature grid + Red/Blue rubber stamp on final signer box
    y -= 16
    sig_y = max(y, 175.0)
    n_sigs = max(1, len(content.signatures))
    step = cw / n_sigs
    for idx, (role_lbl, signer_name) in enumerate(content.signatures):
        sx = left + step * idx + step / 2.0
        c.setFillColor(colors.HexColor("#0f172a"))
        c.setFont(f_bold, 8.6)
        c.drawCentredString(sx, sig_y, role_lbl)
        c.setFont(f_ital, 7.6)
        c.setFillColor(colors.HexColor("#64748b"))
        c.drawCentredString(sx, sig_y - 11, "(Ký, ghi rõ họ tên)")
        c.setFont(f_ital, 9.0)
        c.setFillColor(colors.HexColor("#1e293b"))
        c.drawCentredString(sx, sig_y - 46, signer_name)

    # Rubber Stamp over rightmost signature area
    stamp_hex = "#b91c1c" if content.stamp_color == "red" else "#1d4ed8"
    c.saveState()
    st_x = right - 72.0
    st_y = sig_y - 28.0
    c.translate(st_x, st_y)
    c.rotate(12)
    c.setStrokeColor(colors.HexColor(stamp_hex))
    c.setFillColor(colors.HexColor(stamp_hex))
    c.setLineWidth(1.5)
    c.circle(0, 0, 34, stroke=1, fill=0)
    c.setLineWidth(0.7)
    c.circle(0, 0, 30, stroke=1, fill=0)
    c.setFont(f_bold, 7.2)
    c.drawCentredString(0, 12, "SMARTLOGI JSC")
    c.setFont(f_bold, 7.8)
    c.drawCentredString(0, -2, content.stamp_text[:15])
    c.setFont(f_reg, 6.6)
    c.drawCentredString(0, -14, content.date_display[:10])
    c.restoreState()

    c.showPage()
    c.save()


def _wrap_pil_text(text: str, font: ImageFont.ImageFont, draw: ImageDraw.ImageDraw, max_w: float) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _draw_pil_document(content: IdpDocumentContent, rng: random.Random) -> Image.Image:
    """Draw the same IdpDocumentContent cleanly on an A4-proportioned raster canvas (1480x2094)."""
    W, H = 1480, 2094
    paper_rgb = (249, 248, 244)
    img = Image.new("RGB", (W, H), paper_rgb)
    draw = ImageDraw.Draw(img)

    f_title = _load_pil_font(34, "bold")
    f_h1 = _load_pil_font(25, "bold")
    f_sub = _load_pil_font(22, "italic")
    f_bold = _load_pil_font(20, "bold")
    f_reg = _load_pil_font(20, "regular")
    f_sm = _load_pil_font(18, "regular")
    f_sm_b = _load_pil_font(18, "bold")
    f_st_b = _load_pil_font(17, "bold")

    left, right = 92, W - 92
    cw = right - left
    y = 88

    # Header
    draw.text((left, y), content.company_name, fill=(24, 50, 74), font=f_h1)
    fw = draw.textlength(content.form_code, font=f_sm)
    draw.text((right - fw, y + 4), content.form_code, fill=(71, 85, 105), font=f_sm)
    y += 32
    draw.text((left, y), f"{content.company_branch}  ·  MST: {content.company_mst}", fill=(71, 85, 105), font=f_sm)
    sw = draw.textlength(f"Số: {content.doc_serial}", font=f_sm_b)
    draw.text((right - sw, y), f"Số: {content.doc_serial}", fill=(15, 23, 42), font=f_sm_b)
    y += 28
    draw.text((left, y), f"Địa chỉ: {content.company_address}  |  Hotline: {content.company_hotline}", fill=(71, 85, 105), font=f_sm)
    y += 28
    draw.line([(left, y), (right, y)], fill=(24, 50, 74), width=3)
    y += 38

    # Title + Date
    tw = draw.textlength(content.title, font=f_title)
    draw.text(((W - tw) / 2, y), content.title, fill=(15, 23, 42), font=f_title)
    y += 42
    dw = draw.textlength(content.subtitle, font=f_sub)
    draw.text(((W - dw) / 2, y), content.subtitle, fill=(51, 65, 85), font=f_sub)
    y += 48

    # 2-Column Metadata Box
    box_rows = max(len(content.meta_left), len(content.meta_right))
    box_h = box_rows * 44 + 28
    mid_x = int(left + cw * 0.51)
    draw.rectangle([left, y, right, y + box_h], fill=(244, 247, 250), outline=(148, 163, 184), width=2)
    draw.line([(mid_x, y), (mid_x, y + box_h)], fill=(148, 163, 184), width=2)

    for items, x0, mw in [(content.meta_left, left + 18, int(cw * 0.51 - 32)), (content.meta_right, mid_x + 18, int(cw * 0.49 - 32))]:
        yy = y + 18
        for lbl, val in items:
            lw = draw.textlength(lbl + " ", font=f_bold)
            draw.text((x0, yy), lbl, fill=(51, 65, 85), font=f_bold)
            vlines = _wrap_pil_text(val, f_reg, draw, max(120, mw - lw))
            draw.text((x0 + lw, yy), vlines[0], fill=(15, 23, 42), font=f_reg)
            if len(vlines) > 1:
                yy += 24
                draw.text((x0 + 10, yy), vlines[1][:52], fill=(15, 23, 42), font=f_reg)
            yy += 40
    y += box_h + 36

    # Table Header
    col_ws = [int(cw * f) for f in content.table_col_widths_frac]
    col_ws[-1] += cw - sum(col_ws)
    hdr_h = 50
    draw.rectangle([left, y, right, y + hdr_h], fill=(30, 58, 95), outline=(30, 58, 95), width=2)
    cx = left
    for i, hdr in enumerate(content.table_headers):
        al = content.table_aligns[i]
        hw = draw.textlength(hdr, font=f_bold)
        tx = cx + (col_ws[i] - hw) / 2 if al == "C" else (cx + col_ws[i] - hw - 12 if al == "R" else cx + 12)
        draw.text((tx, y + 14), hdr, fill=(255, 255, 255), font=f_bold)
        cx += col_ws[i]
    y += hdr_h

    # Table Data Rows
    for r_idx, row in enumerate(content.table_rows):
        wrapped_cells = [_wrap_pil_text(str(cell), f_reg, draw, col_ws[i] - 22) for i, cell in enumerate(row)]
        ml = max(len(wc) for wc in wrapped_cells)
        rh = max(50, ml * 28 + 20)
        bg = (255, 255, 255) if r_idx % 2 == 0 else (246, 248, 251)
        draw.rectangle([left, y, right, y + rh], fill=bg, outline=(120, 134, 154), width=2)
        cx = left
        for i, wlines in enumerate(wrapped_cells):
            if i > 0:
                draw.line([(cx, y), (cx, y + rh)], fill=(120, 134, 154), width=2)
            al = content.table_aligns[i]
            yy = y + 13
            for ln in wlines:
                lnw = draw.textlength(ln, font=f_reg)
                tx = cx + (col_ws[i] - lnw) / 2 if al == "C" else (cx + col_ws[i] - lnw - 12 if al == "R" else cx + 12)
                draw.text((tx, yy), ln, fill=(15, 23, 42), font=f_reg)
                yy += 27
            cx += col_ws[i]
        y += rh

    # Summary Rows
    for lbl, val, is_grand in content.summary_rows:
        sh = 50
        bg = (232, 238, 246) if is_grand else (248, 250, 252)
        draw.rectangle([left, y, right, y + sh], fill=bg, outline=(120, 134, 154), width=2)
        font_use = _load_pil_font(22, "bold") if is_grand else f_reg
        draw.text((left + 16, y + 13), lbl, fill=(15, 23, 42), font=font_use)
        vw = draw.textlength(val, font=font_use)
        draw.text((right - vw - 16, y + 13), val, fill=(15, 23, 42), font=font_use)
        y += sh

    y += 32
    draw.text((left, y), "Số tiền bằng chữ:", fill=(15, 23, 42), font=f_bold)
    lblw = draw.textlength("Số tiền bằng chữ:  ", font=f_bold)
    draw.text((left + lblw, y), content.amount_words, fill=(30, 41, 59), font=f_sub)
    y += 38

    for note in content.notes:
        for ln in _wrap_pil_text(f"- {note}", f_sm, draw, cw - 12):
            draw.text((left + 8, y), ln, fill=(51, 65, 85), font=f_sm)
            y += 28

    # Signatures
    y = max(y + 42, H - 360)
    n_sigs = max(1, len(content.signatures))
    step = cw / n_sigs
    for idx, (role_lbl, signer_name) in enumerate(content.signatures):
        sx = left + step * idx + step / 2
        rw = draw.textlength(role_lbl, font=f_bold)
        draw.text((sx - rw / 2, y), role_lbl, fill=(15, 23, 42), font=f_bold)
        sub_t = "(Ký, ghi rõ họ tên)"
        sw_t = draw.textlength(sub_t, font=f_sm)
        draw.text((sx - sw_t / 2, y + 28), sub_t, fill=(100, 116, 139), font=f_sm)
        # Signature pen scribble
        pen_col = (28, 56, 110)
        pts = [(sx - 48 + k * 14, y + 84 + math.sin(k * 1.4 + idx) * 11) for k in range(8)]
        draw.line(pts, fill=pen_col, width=3)
        nw = draw.textlength(signer_name, font=f_sub)
        draw.text((sx - nw / 2, y + 120), signer_name, fill=(30, 41, 59), font=f_sub)

    # Rubber Stamp overlay (RGBA rotated onto canvas)
    stamp_rgb = (185, 28, 28, 175) if content.stamp_color == "red" else (29, 78, 216, 175)
    st_img = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    st_draw = ImageDraw.Draw(st_img)
    st_draw.ellipse([12, 12, 208, 208], outline=stamp_rgb, width=5)
    st_draw.ellipse([22, 22, 198, 198], outline=stamp_rgb, width=2)
    t1 = "SMARTLOGI JSC"
    t2 = content.stamp_text[:15]
    t3 = content.date_display[:10]
    st_draw.text((110 - st_draw.textlength(t1, font=f_st_b) / 2, 58), t1, fill=stamp_rgb, font=f_st_b)
    st_draw.text((110 - st_draw.textlength(t2, font=f_st_b) / 2, 98), t2, fill=stamp_rgb, font=f_st_b)
    st_draw.text((110 - st_draw.textlength(t3, font=f_sm) / 2, 136), t3, fill=stamp_rgb, font=f_sm)
    rot_angle = rng.uniform(-14.0, 16.0)
    st_rot = st_img.rotate(rot_angle, resample=Image.Resampling.BICUBIC)
    img.paste(st_rot, (right - 225, y + 18), st_rot)

    return img


def _apply_media_degradation(img: Image.Image, mode: str, rng: random.Random) -> Image.Image:
    """Apply realistic flatbed-scan or mobile camera degradation to a rendered document image."""
    arr = np.array(img).astype(np.float32)
    h, w, _ = arr.shape

    if mode == "clean_image":
        return img

    if mode == "scanned_pdf":
        # Mild flatbed skew & faint paper texture
        angle = rng.choice([-1.7, -1.1, 1.2, 1.8])
        rot = Image.fromarray(arr.astype(np.uint8)).rotate(
            angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=(238, 237, 233)
        )
        r_arr = np.array(rot).astype(np.float32)
        noise = rng.normalvariate(0.0, 1.0)
        grain = np.fromiter((rng.gauss(0, 2.5) for _ in range(w)), dtype=np.float32)
        r_arr = np.clip(r_arr + grain[None, :, None] + noise, 0, 255)
        return Image.fromarray(r_arr.astype(np.uint8))

    if mode == "camera_noisy":
        # Uneven directional lamp illumination / soft corner shadow + crease line + skew
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx = w * rng.uniform(0.25, 0.75)
        cy = h * rng.uniform(0.20, 0.65)
        dist = np.sqrt(((xx - cx) / w) ** 2 + ((yy - cy) / h) ** 2)
        illum = np.clip(1.03 - 0.28 * dist, 0.72, 1.03)[:, :, None]
        arr = np.clip(arr * illum, 0, 255)

        # Subtle horizontal fold crease across mid-page
        fold_y = int(h * rng.uniform(0.42, 0.56))
        arr[fold_y - 2 : fold_y + 2, :, :] *= 0.90

        out = Image.fromarray(arr.astype(np.uint8))
        # Deskew challenge: rotate 2.4..4.2 deg onto darker wood/desk border
        angle = rng.choice([-3.8, -2.9, 2.7, 3.6])
        out = out.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=(205, 198, 188))
        out = out.filter(ImageFilter.GaussianBlur(radius=0.55))

        # Slight sensor speckle
        np_out = np.array(out).astype(np.float32)
        rng_np = np.random.default_rng(rng.randint(1, 999999))
        np_out = np.clip(np_out + rng_np.normal(0.0, 4.2, size=np_out.shape), 0, 255)
        return Image.fromarray(np_out.astype(np.uint8))

    if mode == "blurry_unreadable":
        out = img.rotate(rng.uniform(-4.0, 4.0), resample=Image.Resampling.BICUBIC, fillcolor=(185, 182, 178))
        out = out.filter(ImageFilter.GaussianBlur(radius=5.0))
        np_out = np.array(out).astype(np.float32) * 0.80
        return Image.fromarray(np.clip(np_out, 0, 255).astype(np.uint8))

    return img


def render_scanned_pdf(content: IdpDocumentContent, path: Path, rng: random.Random) -> None:
    """Render an image-only PDF (0 embedded text objects) requiring PyMuPDF + OCR fallback."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pil_img = _apply_media_degradation(_draw_pil_document(content, rng), "scanned_pdf", rng)
    buf = io.BytesIO()
    pil_img.save(buf, format="JPEG", quality=82)
    pdf = pymupdf.open()
    page = pdf.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=buf.getvalue())
    pdf.save(str(path), garbage=4, deflate=True)
    pdf.close()


def render_image_document(content: IdpDocumentContent, path: Path, mode: str, rng: random.Random) -> None:
    """Render a realistic PNG/JPG document photo or flatbed scan (< 2 MB, safe under 5 MB NFR-07)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pil_img = _apply_media_degradation(_draw_pil_document(content, rng), mode, rng)
    fmt = "JPEG" if path.suffix.lower() in {".jpg", ".jpeg"} else "PNG"
    if fmt == "JPEG":
        q = 82 if mode == "camera_noisy" else (75 if mode == "blurry_unreadable" else 90)
        pil_img.save(path, format="JPEG", quality=q, optimize=True)
    else:
        if mode in {"camera_noisy", "blurry_unreadable"}:
            # Simulate realistic mobile ISP/JPEG quantization so PNG stays ~0.8-1.8 MB (not >5 MB raw noise)
            jpg_buf = io.BytesIO()
            pil_img.save(jpg_buf, format="JPEG", quality=82 if mode == "camera_noisy" else 75)
            jpg_buf.seek(0)
            pil_img = Image.open(jpg_buf).convert("RGB")
        pil_img.save(path, format="PNG", optimize=True, compress_level=9)
