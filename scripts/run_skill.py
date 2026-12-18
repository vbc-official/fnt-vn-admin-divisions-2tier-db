#!/usr/bin/env python3
"""Python runner and input validator for fnt-vn-admin-divisions-2tier-db."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "410",
  "slug": "fnt-vn-admin-divisions-2tier-db",
  "title": "Chuẩn hóa CSDL địa giới hành chính Việt Nam 2 cấp (Tỉnh - Xã/Phường mới)",
  "description": "Thiết kế lược đồ cơ sở dữ liệu địa giới hành chính Việt Nam theo mô hình 2 cấp (Tỉnh/Thành phố trực thuộc TW - Xã/Phường/Đặc khu), hỗ trợ ánh xạ chuyển đổi từ dữ liệu cũ 3 cấp (Tỉnh - Huyện - Xã) không làm gãy đơn hàng lịch sử.",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Bảng dữ liệu địa giới chuẩn mới",
      "detail": "Danh sách Tỉnh/TP (cấp 1) và Xã/Phường/Đặc khu (cấp 2) kèm mã hành chính chuẩn và tên gọi chính thức."
    },
    {
      "field": "Bảng dữ liệu địa giới 3 cấp hiện có",
      "detail": "Dữ liệu Tỉnh - Huyện - Xã đang lưu trong hệ thống hiện tại cần chuyển đổi."
    },
    {
      "field": "Bảng ánh xạ sáp nhập/chuyển đổi",
      "detail": "Quy tắc mapping từ (Mã Huyện cũ, Mã Xã cũ) sang (Mã Tỉnh mới, Mã Xã mới) kèm ngày hiệu lực."
    },
    {
      "field": "Danh sách đối tác API bên ngoài",
      "detail": "Các hãng vận chuyển, cổng hóa đơn điện tử để xây dựng bảng mapping ID riêng của từng đối tác."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Thiết kế Schema CSDL hỗ trợ 2 cấp và trạng thái lịch sử",
      "actions": [
        "Tạo bảng admin_provinces (code, name, short_name, slug, is_active) và admin_wards (code, province_code, name, type, slug, is_active, effective_from).",
        "Tạo thêm bảng admin_division_mappings (old_province_code, old_district_code, old_ward_code, new_province_code, new_ward_code, transition_note) để tra cứu chuyển đổi."
      ]
    },
    {
      "stepTitle": "Thiết kế bảng lưu địa chỉ người dùng & đơn hàng chuẩn",
      "actions": [
        "Trên bảng user_addresses lưu chuẩn 2 cấp (province_code, ward_code, street_address) kèm trường full_address_text.",
        "Trên bảng orders/invoices bắt buộc snapshot (sao chép cứng) tên Tỉnh, tên Xã tại thời điểm đặt hàng để chứng từ cũ không bị biến dạng khi địa giới thay đổi."
      ]
    },
    {
      "stepTitle": "Xây dựng lớp Mapping sang các hãng vận chuyển",
      "actions": [
        "Tạo bảng external_location_mappings (internal_ward_code, provider, external_province_id, external_district_id, external_ward_code).",
        "Trong giai đoạn hãng vận chuyển chưa kịp bỏ tham số district_id ở API, tự động tra cứu external_district_id từ bảng mapping để API giao vận vẫn chạy thông suốt."
      ]
    },
    {
      "stepTitle": "Viết Script chuyển đổi dữ liệu địa chỉ cũ (Data Migration)",
      "actions": [
        "Chạy batch job đối chiếu các địa chỉ 3 cấp cũ qua bảng admin_division_mappings để điền mã 2 cấp mới.",
        "Đánh dấu cờ needs_review = true cho các địa chỉ bị chia tách phức tạp hoặc không khớp tự động để nhắc người dùng xác nhận lại ở lần đặt hàng tiếp theo."
      ]
    },
    {
      "stepTitle": "Tối ưu tìm kiếm & giao diện chọn địa chỉ (Cascade Select / Autocomplete)",
      "actions": [
        "Cung cấp API tìm kiếm nhanh theo tên không dấu (ví dụ 'phuong sai gon', 'xa binh chanh') trả về cặp Tỉnh - Xã mới chỉ trong 1 bước chọn hoặc 2 dropdown.",
        "Cache toàn bộ cây địa giới 2 cấp dạng JSON tĩnh trên CDN/Redis để tải tức thì ở Frontend."
      ]
    }
  ],
  "rules": [
    "Địa chỉ hiển thị chuẩn 2 cấp: [Số nhà, Đường/Thôn/Ấp], [Xã/Phường/Đặc khu], [Tỉnh/Thành phố].",
    "Chứng từ kế toán, hóa đơn, đơn hàng đã phát hành phải dùng dữ liệu snapshot tại thời điểm phát hành, không join động sang bảng danh mục đang thay đổi.",
    "Không bao giờ xóa bản ghi mã địa giới cũ khỏi DB; chỉ đánh dấu is_active = false và trỏ replaced_by_code sang mã mới."
  ],
  "pitfalls": [
    "Xóa trắng bảng Quận/Huyện cũ làm toàn bộ đơn hàng và báo cáo doanh thu theo khu vực trong quá khứ bị lỗi NULL hoặc mất dữ liệu.",
    "Cập nhật thẳng tên Tỉnh/Xã mới mà quên đồng bộ bảng mapping với API hãng vận chuyển (vốn vẫn có thể yêu cầu district_id).",
    "Không chuẩn hóa tên không dấu và các biến thể viết tắt (TP., P., Q., X.) khiến người dùng tìm kiếm địa chỉ không ra."
  ],
  "checklist": [
    "File SQL Migration tạo cấu trúc bảng 2 cấp (admin_provinces, admin_wards, admin_division_mappings, external_location_mappings).",
    "Script import và chuyển đổi dữ liệu từ danh mục cũ sang danh mục 2 cấp mới.",
    "API Autocomplete / Cascading Dropdown địa chỉ 2 cấp có cache Redis/CDN.",
    "Cơ chế snapshot địa chỉ trên bảng đơn hàng và hóa đơn."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
