<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-vn-admin-divisions-2tier-db.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal', 'Playbook')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-vn-admin-divisions-2tier-db'
)

$ErrorActionPreference = 'Stop'
$SkillId = '410'
$SkillSlug = 'fnt-vn-admin-divisions-2tier-db'
$RepoUrl = 'https://github.com/vbc-official/fnt-vn-admin-divisions-2tier-db.git'

$RequiredInputs = @(
    @{ Field = 'Bảng dữ liệu địa giới chuẩn mới'; Detail = 'Danh sách Tỉnh/TP (cấp 1) và Xã/Phường/Đặc khu (cấp 2) kèm mã hành chính chuẩn và tên gọi chính thức.' },
    @{ Field = 'Bảng dữ liệu địa giới 3 cấp hiện có'; Detail = 'Dữ liệu Tỉnh - Huyện - Xã đang lưu trong hệ thống hiện tại cần chuyển đổi.' },
    @{ Field = 'Bảng ánh xạ sáp nhập/chuyển đổi'; Detail = 'Quy tắc mapping từ (Mã Huyện cũ, Mã Xã cũ) sang (Mã Tỉnh mới, Mã Xã mới) kèm ngày hiệu lực.' },
    @{ Field = 'Danh sách đối tác API bên ngoài'; Detail = 'Các hãng vận chuyển, cổng hóa đơn điện tử để xây dựng bảng mapping ID riêng của từng đối tác.' }
)
$Checklist = @(
    'File SQL Migration tạo cấu trúc bảng 2 cấp (admin_provinces, admin_wards, admin_division_mappings, external_location_mappings).',
    'Script import và chuyển đổi dữ liệu từ danh mục cũ sang danh mục 2 cấp mới.',
    'API Autocomplete / Cascading Dropdown địa chỉ 2 cấp có cache Redis/CDN.',
    'Cơ chế snapshot địa chỉ trên bảng đơn hàng và hóa đơn.'
)

$WorkflowSteps = @(
    @{ Step = 'Thiết kế Schema CSDL hỗ trợ 2 cấp và trạng thái lịch sử'; Actions = @('Tạo bảng admin_provinces (code, name, short_name, slug, is_active) và admin_wards (code, province_code, name, type, slug, is_active, effective_from).', 'Tạo thêm bảng admin_division_mappings (old_province_code, old_district_code, old_ward_code, new_province_code, new_ward_code, transition_note) để tra cứu chuyển đổi.') },
    @{ Step = 'Thiết kế bảng lưu địa chỉ người dùng & đơn hàng chuẩn'; Actions = @('Trên bảng user_addresses lưu chuẩn 2 cấp (province_code, ward_code, street_address) kèm trường full_address_text.', 'Trên bảng orders/invoices bắt buộc snapshot (sao chép cứng) tên Tỉnh, tên Xã tại thời điểm đặt hàng để chứng từ cũ không bị biến dạng khi địa giới thay đổi.') },
    @{ Step = 'Xây dựng lớp Mapping sang các hãng vận chuyển'; Actions = @('Tạo bảng external_location_mappings (internal_ward_code, provider, external_province_id, external_district_id, external_ward_code).', 'Trong giai đoạn hãng vận chuyển chưa kịp bỏ tham số district_id ở API, tự động tra cứu external_district_id từ bảng mapping để API giao vận vẫn chạy thông suốt.') },
    @{ Step = 'Viết Script chuyển đổi dữ liệu địa chỉ cũ (Data Migration)'; Actions = @('Chạy batch job đối chiếu các địa chỉ 3 cấp cũ qua bảng admin_division_mappings để điền mã 2 cấp mới.', 'Đánh dấu cờ needs_review = true cho các địa chỉ bị chia tách phức tạp hoặc không khớp tự động để nhắc người dùng xác nhận lại ở lần đặt hàng tiếp theo.') },
    @{ Step = 'Tối ưu tìm kiếm & giao diện chọn địa chỉ (Cascade Select / Autocomplete)'; Actions = @('Cung cấp API tìm kiếm nhanh theo tên không dấu (ví dụ ''phuong sai gon'', ''xa binh chanh'') trả về cặp Tỉnh - Xã mới chỉ trong 1 bước chọn hoặc 2 dropdown.', 'Cache toàn bộ cây địa giới 2 cấp dạng JSON tĩnh trên CDN/Redis để tải tức thì ở Frontend.') }
)
$Rules = @(
    'Địa chỉ hiển thị chuẩn 2 cấp: [Số nhà, Đường/Thôn/Ấp], [Xã/Phường/Đặc khu], [Tỉnh/Thành phố].',
    'Chứng từ kế toán, hóa đơn, đơn hàng đã phát hành phải dùng dữ liệu snapshot tại thời điểm phát hành, không join động sang bảng danh mục đang thay đổi.',
    'Không bao giờ xóa bản ghi mã địa giới cũ khỏi DB; chỉ đánh dấu is_active = false và trỏ replaced_by_code sang mã mới.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Chuẩn hóa CSDL địa giới hành chính Việt Nam 2 cấp (Tỉnh - Xã/Phường mới)'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Playbook' {
        Write-Output "Playbook for $SkillSlug ($SkillId)"
        for ($i = 0; $i -lt $WorkflowSteps.Count; $i++) {
            Write-Output ("{0}. {1}" -f ($i + 1), $WorkflowSteps[$i].Step)
            foreach ($act in $WorkflowSteps[$i].Actions) { Write-Output "   - $act" }
        }
        Write-Output "Rules:"
        foreach ($r in $Rules) { Write-Output "  * $r" }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
