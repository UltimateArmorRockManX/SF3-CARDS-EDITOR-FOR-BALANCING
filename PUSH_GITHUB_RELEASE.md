# Push GitHub và phát hành 0.1

Chạy PowerShell ở thư mục có `START_WINDOWS.bat` và `.git`.
Commit chỉ gồm các đường dẫn trong `RELEASE_FILES.json`. `.gitignore` dùng danh
sách cho phép; tài nguyên nghiên cứu riêng vẫn nằm tại máy và không bị xóa.
Không dùng `git add -f` cho ROM, save/state, `OWNER_ASSETS`, `.tools`, `WORK_L09`,
`EVIDENCE`, `ANALYSIS`, `READY_*` hoặc `FILE_TEST_CHO_BAN_XOA`.

## 1. Kiểm tra commit đã chuẩn bị

```powershell
git status --short
git log -1 --oneline
py -3 tools/release_audit.py
git ls-files
```

Audit phải báo PASS, không có file ngoài danh sách. Với chỉnh sửa sau này, thêm
đúng file cần thiết rồi kiểm tra lại; file mới cần được duyệt và thêm vào cả
`RELEASE_FILES.json` lẫn `.gitignore` trước khi commit.

## 2. Push thủ công

Tạo một repository trống trên GitHub, không tạo sẵn README/license/gitignore.
Thay `TEN_TAI_KHOAN` và `TEN_REPO` bằng thông tin của bạn:

```powershell
git remote add origin https://github.com/TEN_TAI_KHOAN/TEN_REPO.git
git remote -v
git push -u origin main
```

Nếu đã có `origin`, xem `git remote -v` và dùng `git remote set-url origin URL`
khi muốn đổi. Không cần force push. GitHub sẽ yêu cầu đăng nhập bằng cơ chế Git
đã cấu hình trên máy. Agent không thực hiện các lệnh push này.

## 3. Tag và tạo release

Sau khi kiểm tra repo trên GitHub đúng file:

```powershell
git tag -a v0.1 -m "SF3 CardStudio 0.1 preview"
git push origin v0.1
```

Trên GitHub, vào **Releases → Draft a new release**, chọn tag `v0.1`, đặt tên
`SF3 CardStudio 0.1`, dán nội dung `RELEASE_NOTES.md`, chọn **pre-release** và
publish. GitHub tự tạo source ZIP/TAR từ tag; không nén cả workspace để đính kèm.

Nếu dùng GitHub CLI, có thể tạo bản nháp rồi xem trước trên web:

```powershell
gh release create v0.1 --verify-tag --draft --prerelease --title "SF3 CardStudio 0.1" --notes-file RELEASE_NOTES.md
```

Muốn tạo ZIP riêng chỉ từ commit đã kiểm tra:

```powershell
New-Item -ItemType Directory -Path RELEASE_OUTPUT -Force
git archive --format=zip --output=RELEASE_OUTPUT/CardStudio-v0.1-source.zip HEAD
Get-FileHash RELEASE_OUTPUT/CardStudio-v0.1-source.zip -Algorithm SHA256
```

ZIP này không chứa file bị ignore. `RELEASE_OUTPUT` không được đưa vào Git.
Không đính kèm thư mục ROM/save/state hoặc file ZIP toàn bộ dự án.

Tài liệu chính thức: [đưa repo local lên GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github?platform=windows),
[GitHub CLI tạo release](https://cli.github.com/manual/gh_release_create).
