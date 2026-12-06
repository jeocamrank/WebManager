# WebManager

Ứng dụng Windows để gom Chrome và Cốc Cốc vào một thanh chung. Menu **+** cho phép thêm cả cửa sổ đang mở, thêm từng tab theo hồ sơ hoặc mở một tab mới. Hai thao tác theo hồ sơ dùng tiện ích WebManager.

## Mở bản phát triển

Trên Windows với Python 3.12 x64, chạy từ thư mục dự án.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m webmanager
```

Mặc định, WebManager hiển thị cửa sổ trình duyệt ngay dưới thanh tab. Mở menu **+**, chọn **Thêm cửa sổ…** rồi bấm vào cửa sổ Chrome hoặc Cốc Cốc bạn muốn xem. Thao tác này dùng cửa sổ đang mở và có thể thực hiện ngay trước khi cài tiện ích.

Để dùng WebManager như thanh chuyển đổi giữa các cửa sổ trên desktop, chạy với `--separate`.

```powershell
.\.venv\Scripts\python.exe -m webmanager --separate
.\dist\WebManagerPortable\WebManager\WebManager.exe --separate
```

Trong chế độ mặc định (`--dock`), Chrome và Cốc Cốc vẫn là cửa sổ độc lập của Windows. Sau khi thoát toàn màn hình, trình duyệt trở về vùng nội dung của WebManager. Bấm **Bỏ khỏi thanh chung** trên mục cuối cùng của cửa sổ hoặc bấm **X** ở góc trên bên phải để trả cửa sổ về vị trí và trạng thái ban đầu. Nếu buộc dừng WebManager, cửa sổ trình duyệt vẫn mở và có thể ở vị trí vừa dùng.

Trên **hồ sơ kiểm thử**, có thể dùng `--embed` để thử ghép cửa sổ trực tiếp. Trong phép thử buộc dừng WebManager ở chế độ này, cả Chrome và Cốc Cốc đều mất cửa sổ đã ghép.

Kéo chữ **WebManager** hoặc vùng trống trên thanh tab để di chuyển cửa sổ. Nháy đúp vào chữ **WebManager** để phóng to hoặc khôi phục.

Kéo một tab trên thanh chung sang trái hoặc phải để đổi thứ tự. Bạn cũng có thể bấm chuột phải rồi chọn **Dời sang trái** hoặc **Dời sang phải**. Mỗi mục có biểu tượng Chrome hoặc Cốc Cốc, tiêu đề trang và nhãn hồ sơ nếu có. Rê chuột lên tab để xem đầy đủ tiêu đề, trình duyệt và tên miền khi tiện ích đã cung cấp thông tin này.

## Tạo bản portable và kết nối extension

```powershell
.\.venv\Scripts\python.exe -m pip install -e '.[build]'
.\packaging\build.ps1
```

1. Giữ các thư mục trong `dist\WebManagerPortable` cùng nhau. Mở `WebManager\WebManager.exe`.
2. Chạy `.\register-native-host.ps1 -Browser Chrome` từ thư mục portable để đăng ký host cho tài khoản Windows hiện tại. Muốn thử Cốc Cốc, chạy với `-Browser CocCoc`.
3. Trong từng hồ sơ cần quản lý, mở trang quản lý tiện ích, bật chế độ nhà phát triển và dùng **Tải tiện ích đã giải nén** với thư mục `extension` trong bản portable. Sau khi cập nhật WebManager hoặc đăng ký lại host, bấm **Tải lại** ở extension để trình duyệt dùng bản đi kèm hiện tại.
4. Để thêm một tab từ trình duyệt vào thanh chung, chọn **+ → Thêm tab đang mở…**, rồi bấm vào mục hoặc kéo mục lên thanh chung. Bạn cũng có thể bấm **Thêm tab này** từ biểu tượng extension và xác nhận cửa sổ nguồn nếu được hỏi.
5. Khi gỡ kết nối, chạy `.\register-native-host.ps1 -Browser Chrome -Unregister` cho trình duyệt đã đăng ký và gỡ extension khỏi các hồ sơ đã chọn.

Khi chuyển bản portable sang thư mục khác, chạy lại script đăng ký từ thư mục mới cho từng trình duyệt cần dùng. Mỗi trình duyệt lưu đường dẫn host riêng. Sau đó bấm **Tải lại** tiện ích để kết nối với host ở thư mục mới.

## Kiểm tra

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

[Kế hoạch triển khai](IMPLEMENTATION_PLAN.md) · [Kết quả kiểm thử Windows](docs/windows-test-results.md)
