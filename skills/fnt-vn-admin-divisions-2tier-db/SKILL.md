---
name: fnt-vn-admin-divisions-2tier-db
description: >-
  Kích hoạt khi: Xây dựng mới hoặc nâng cấp module địa chỉ giao hàng, khai báo thuế, hồ sơ nhân sự theo mô hình chính quyền địa phương 2 cấp của Việt Nam. Thiết kế lược đồ cơ sở dữ liệu địa giới hành chính Việt Nam theo mô hình 2 cấp (Tỉnh/Thành phố trực thuộc TW - Xã/Phường/Đặc khu), hỗ trợ ánh xạ chuyển đổi từ dữ liệu cũ 3 cấp (Tỉnh - Huyện - Xã) không làm gãy đơn hàng lịch sử. Đầu ra: File SQL Migration tạo cấu trúc bảng 2 cấp (admin_provinces, admin_wards, admin_division_mappings, external_location_mappings).
---

# Chuẩn hóa CSDL địa giới hành chính Việt Nam 2 cấp (Tỉnh - Xã/Phường mới)

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Repository:** `vbc-official/fnt-vn-admin-divisions-2tier-db`

## 1. Khi nào kích hoạt
- Xây dựng mới hoặc nâng cấp module địa chỉ giao hàng, khai báo thuế, hồ sơ nhân sự theo mô hình chính quyền địa phương 2 cấp của Việt Nam.
- Cần chuyển đổi (migrate) dữ liệu khách hàng, kho bãi và đơn hàng lịch sử từ cấu trúc 3 cấp cũ sang cấu trúc 2 cấp mới.
- Cần đồng bộ địa chỉ nội bộ với các đối tác giao vận (GHN, GHTK, Viettel Post) hoặc cơ quan thuế trong giai đoạn chuyển tiếp.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Chủ trương sắp xếp đơn vị hành chính và tổ chức chính quyền địa phương 2 cấp (cấp Tỉnh và cấp Cơ sở là Xã/Phường/Đặc khu, bỏ cấp Huyện).
- Danh mục mã đơn vị hành chính Việt Nam theo chuẩn Tổng cục Thống kê / Bộ Nội vụ làm khóa tham chiếu chuẩn.
- Nguyên tắc toàn vẹn dữ liệu lịch sử (Historical Data Integrity): không xóa cứng mã địa giới cũ mà dùng bảng ánh xạ chuyển tiếp.

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Bảng dữ liệu địa giới chuẩn mới** | Danh sách Tỉnh/TP (cấp 1) và Xã/Phường/Đặc khu (cấp 2) kèm mã hành chính chuẩn và tên gọi chính thức. |
| **Bảng dữ liệu địa giới 3 cấp hiện có** | Dữ liệu Tỉnh - Huyện - Xã đang lưu trong hệ thống hiện tại cần chuyển đổi. |
| **Bảng ánh xạ sáp nhập/chuyển đổi** | Quy tắc mapping từ (Mã Huyện cũ, Mã Xã cũ) sang (Mã Tỉnh mới, Mã Xã mới) kèm ngày hiệu lực. |
| **Danh sách đối tác API bên ngoài** | Các hãng vận chuyển, cổng hóa đơn điện tử để xây dựng bảng mapping ID riêng của từng đối tác. |

## 4. Quy trình thực hiện từng bước
### Bước 1: Thiết kế Schema CSDL hỗ trợ 2 cấp và trạng thái lịch sử
  - Tạo bảng admin_provinces (code, name, short_name, slug, is_active) và admin_wards (code, province_code, name, type, slug, is_active, effective_from).
  - Tạo thêm bảng admin_division_mappings (old_province_code, old_district_code, old_ward_code, new_province_code, new_ward_code, transition_note) để tra cứu chuyển đổi.

### Bước 2: Thiết kế bảng lưu địa chỉ người dùng & đơn hàng chuẩn
  - Trên bảng user_addresses lưu chuẩn 2 cấp (province_code, ward_code, street_address) kèm trường full_address_text.
  - Trên bảng orders/invoices bắt buộc snapshot (sao chép cứng) tên Tỉnh, tên Xã tại thời điểm đặt hàng để chứng từ cũ không bị biến dạng khi địa giới thay đổi.

### Bước 3: Xây dựng lớp Mapping sang các hãng vận chuyển
  - Tạo bảng external_location_mappings (internal_ward_code, provider, external_province_id, external_district_id, external_ward_code).
  - Trong giai đoạn hãng vận chuyển chưa kịp bỏ tham số district_id ở API, tự động tra cứu external_district_id từ bảng mapping để API giao vận vẫn chạy thông suốt.

### Bước 4: Viết Script chuyển đổi dữ liệu địa chỉ cũ (Data Migration)
  - Chạy batch job đối chiếu các địa chỉ 3 cấp cũ qua bảng admin_division_mappings để điền mã 2 cấp mới.
  - Đánh dấu cờ needs_review = true cho các địa chỉ bị chia tách phức tạp hoặc không khớp tự động để nhắc người dùng xác nhận lại ở lần đặt hàng tiếp theo.

### Bước 5: Tối ưu tìm kiếm & giao diện chọn địa chỉ (Cascade Select / Autocomplete)
  - Cung cấp API tìm kiếm nhanh theo tên không dấu (ví dụ 'phuong sai gon', 'xa binh chanh') trả về cặp Tỉnh - Xã mới chỉ trong 1 bước chọn hoặc 2 dropdown.
  - Cache toàn bộ cây địa giới 2 cấp dạng JSON tĩnh trên CDN/Redis để tải tức thì ở Frontend.

## 5. Công thức & Quy tắc kiểm soát
- Địa chỉ hiển thị chuẩn 2 cấp: [Số nhà, Đường/Thôn/Ấp], [Xã/Phường/Đặc khu], [Tỉnh/Thành phố].
- Chứng từ kế toán, hóa đơn, đơn hàng đã phát hành phải dùng dữ liệu snapshot tại thời điểm phát hành, không join động sang bảng danh mục đang thay đổi.
- Không bao giờ xóa bản ghi mã địa giới cũ khỏi DB; chỉ đánh dấu is_active = false và trỏ replaced_by_code sang mã mới.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Xóa trắng bảng Quận/Huyện cũ làm toàn bộ đơn hàng và báo cáo doanh thu theo khu vực trong quá khứ bị lỗi NULL hoặc mất dữ liệu.
- [!] Cập nhật thẳng tên Tỉnh/Xã mới mà quên đồng bộ bảng mapping với API hãng vận chuyển (vốn vẫn có thể yêu cầu district_id).
- [!] Không chuẩn hóa tên không dấu và các biến thể viết tắt (TP., P., Q., X.) khiến người dùng tìm kiếm địa chỉ không ra.

### Checklist đầu ra bắt buộc
- [ ] File SQL Migration tạo cấu trúc bảng 2 cấp (admin_provinces, admin_wards, admin_division_mappings, external_location_mappings).
- [ ] Script import và chuyển đổi dữ liệu từ danh mục cũ sang danh mục 2 cấp mới.
- [ ] API Autocomplete / Cascading Dropdown địa chỉ 2 cấp có cache Redis/CDN.
- [ ] Cơ chế snapshot địa chỉ trên bảng đơn hàng và hóa đơn.
