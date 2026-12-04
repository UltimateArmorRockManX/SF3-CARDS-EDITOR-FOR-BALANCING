# SF3 CardStudio 0.1

Trong menu **Công cụ**, bật **Việt hóa menu / card / Ability (không dấu)** rồi
xuất ROM để áp dụng. Gói hiện có tên tiếng Anh và mô tả Việt ngắn cho 397 card,
cùng các nhãn menu, Ability và MegaMan Info đã chọn. Một số nhãn/thông báo vẫn
là tiếng Nhật; thoại story giữ nguyên. Tên card được viết gọn để vừa khung game.
Chỉnh tên/mô tả riêng trong project được ưu tiên hơn gói dịch.

Khóa kết nối Wi-Fi theo dấu vân tay còn đang nghiên cứu, chưa được triển khai
hoặc kiểm thử. Bản này chưa bảo đảm cách ly ROM sửa với ROM gốc hay bản sửa khác.

Trình chỉnh card cho Mega Man Star Force 3 trên Nintendo DS, giao diện tiếng Việt.
Bản 0.1 phát hành dạng mã nguồn, dùng Python 3.10 trở lên có Tcl/Tk.

## Chạy trên Windows

1. Cài Python có Tcl/Tk và Python Launcher (`py`).
2. Giải nén hoặc clone repo, chạy `START_WINDOWS.bat`.
3. Chọn **Mở ROM**, rồi tìm card bằng ID hoặc tên tiếng Anh.
4. Chỉnh trong **Dữ liệu card**, **Damage hàng loạt** hoặc **Chỉnh hiệu ứng**.
5. Lưu thay đổi vào project, sau đó **Xuất ROM / BPS**. Lưu project JSON để sửa tiếp.
6. Tab **Cấp card vào Folder** tạo mã Action Replay để thử card trong game.

`Ctrl+O`: mở ROM; `Ctrl+S`: lưu project; `Ctrl+E`: chỉnh hiệu ứng.
Menu **Thêm tác vụ** chứa hồi HP, hỗ trợ/ô sân và modifier cho card trước.
Menu **Công cụ** chứa ghi đè, khôi phục backup và công cụ nghiên cứu cũ.

Không cần gói pip cho giao diện và chỉnh metadata. Biên dịch chương trình hiệu ứng
native cần LLVM có `clang`, `ld.lld`, `llvm-objcopy`, `llvm-nm` trong `PATH`.
Toolchain và emulator được cài riêng, không nằm trong bản phát hành.

## ROM và dữ liệu

Tự cung cấp ROM của bạn. BA/RJ Nhật Rev.01 gốc và nền M13 đúng checksum được hỗ trợ.
Ứng dụng mở file ROM bất kỳ để kiểm tra; nếu chưa xác định được bố cục thì hiện
thông báo và không ghi bằng địa chỉ phỏng đoán. Backend native mới hiện chủ yếu
dành cho BA đã xác minh; hỗ trợ metadata RJ không đồng nghĩa mọi hiệu ứng chạy RJ.

Giữ ROM nền cùng project và bản xuất. Bản xuất có audit JSON để khôi phục cấu hình;
không đổi hoặc làm mất file nền mà audit tham chiếu. Khi cần nhận diện một ROM đã
được công cụ khác sửa, có thể cung cấp nền đúng checksum tại
`OWNER_ASSETS/BA_M13.nds` hoặc `OWNER_ASSETS/RJ_M13.nds` trên máy cá nhân.
Các file này bị loại khỏi Git. Không dùng tên file làm bằng chứng nhận diện bố cục.

Repo chỉ chứa mã nguồn, bảng chữ, bản vá khởi tạo BPS, payload do editor dùng và
một phiên bản thư viện đang hoạt động. ROM, ảnh trích xuất, save/state, trace và
bằng chứng thử nghiệm riêng không được đóng gói. Tham chiếu/hash bằng chứng trong
registry mô tả nguồn gốc; bản công khai không kèm bộ dữ liệu nghiên cứu để replay.

## Khả năng và giới hạn

- Chỉnh damage cơ sở, tên/mô tả, Standard/Mega/Giga và White độc lập, hệ và các
  thuộc tính card. Damage từng hit có thể ưu tiên hơn damage cơ sở.
- Các family đã có backend cho phép chỉnh từng hit/pha; chọn nhiều hit để sửa
  chung các trường muốn đổi. Giá trị hỗn hợp để trống không có nghĩa là bằng 0.
- Các form hỗ trợ có backend riêng cho những cơ chế đã xác minh. Double Stone
  cho chỉnh HP riêng hai khối đá, mặc định 300/300, giữ cách đặt và input native.
- ID399 chỉ được tạo khi bấm tạo card mới. ID1–397 có đường sửa metadata;
  ID398/400–406 thử nghiệm. Engine chưa mở rộng ID407 trở lên.

395 card có ít nhất một đường chỉnh một phần; con số này không chứng minh toàn bộ
ngữ nghĩa/context đã hoàn chỉnh. Acid Illegal (207) và Undead Rebirth (270) được
hoãn. Chỉnh input phụ/tương tác đặc biệt, trình soạn trực quan chuyển động,
animation/object/hitbox và Noise/Kaizou Gear còn thiếu. Đọc
[ghi chú 0.1](RELEASE_NOTES.md) trước khi thử backend mới.

## Kiểm tra bản phân phối

Trong repo Git: `py -3 tools/release_audit.py` kiểm tra danh sách được theo dõi.
`py -3 tools/smoke_release.py` kiểm tra khởi động và nạp thư viện.
Thêm `--rom "đường-dẫn-ROM-nền.nds"` để kiểm tra chỉnh damage và biên dịch mẫu
trong RAM; không xuất ROM/state. Các kiểm tra này không thay thế kiểm thử gameplay.

Hướng dẫn cho người phát hành: [PUSH_GITHUB_RELEASE.md](PUSH_GITHUB_RELEASE.md).
