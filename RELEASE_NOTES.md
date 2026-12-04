# SF3 CardStudio 0.1 — bản thử nghiệm

Bản mã nguồn đầu tiên để chỉnh card và thử các backend native đã có bằng chứng.
Không kèm ROM, save/state, emulator, toolchain hoặc dữ liệu nghiên cứu riêng.

- Việt hóa không dấu tùy chọn trong menu Công cụ: 397 tên card tiếng Anh,
  397 mô tả card, 139 tên và 58 mô tả Ability không rỗng, 405 đoạn nhãn menu/
  form/Noise Info. Giữ thoại story và lệnh điều khiển gốc; còn nhãn/thông báo
  tiếng Nhật. Đã kiểm tra biên dịch/readback trong RAM cho BA/RJ và các màn hình
  card, Ability, MegaMan Info trên BA; chưa kiểm chứng mọi màn hình/gameplay.
- Khóa Wi-Fi theo dấu vân tay chưa được triển khai hoặc kiểm thử.
- Tìm bằng ID và tên tiếng Anh, các form chỉnh nằm trong cùng cửa sổ.
- Chỉnh damage hàng loạt, loại Standard/Mega/Giga và White độc lập.
- Xem các giá trị hiệu ứng hiện tại đã biết; cấu hình riêng từng hit/pha và sửa
  nhiều hit cùng lúc trên các family đã đăng ký backend.
- Các form hỗ trợ/ô sân, barrier/aura và modifier theo phạm vi đã xác minh.
- Double Stone: HP riêng cho hai khối đá, 1–32767, mặc định 300/300; giữ native
  action, input, vị trí và vòng đời. Khối đầu không đặt được không làm dồn HP
  sang khối sau.
- Giao diện gọn hơn, thông báo thường hiện tại chỗ; Folder là tab chính.

395 card có đường chỉnh một phần; toàn bộ thư viện hiệu ứng chưa hoàn chỉnh.
Acid Illegal 207 và Undead Rebirth 270 được hoãn. Các context chưa kiểm chứng,
kháng/va chạm đặc biệt và một số tương tác native vẫn còn khoảng trống.
UI input phụ, animation/object/hitbox mới và Noise/Kaizou Gear chưa hoàn tất.
ID407 trở lên chưa có đường sử dụng hoàn chỉnh trong engine.

Yêu cầu: Python 3.10+ có Tcl/Tk; LLVM trong PATH khi biên dịch hiệu ứng native.
BA/RJ Nhật Rev.01/nền M13 đúng checksum; backend native mới chủ yếu BA.
Đây là bản thử nghiệm, cần kiểm tra thay đổi trong game bằng ROM do bạn cung cấp.
