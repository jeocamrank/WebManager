# Kết quả kiểm thử WebManager trên Windows

Ngày 05/12/2026. Máy thử dùng Windows 10 build 19045 và PySide6 Essentials 6.12.1. Đợt kiểm tra nhập liệu và YouTube dùng Python 3.12.0 x64, Chrome 158.0.8127.108 và Cốc Cốc 156.0.8078.102. Đợt trước đã thử Chrome 158.0.8127.37. Dùng hồ sơ trình duyệt tạm để thử trang mẫu cục bộ và các trang công khai.

| Kịch bản | Kết quả |
| --- | --- |
| Điểm chạy Python | Cài editable thành công. Khởi động được cửa sổ Qt và máy chủ IPC. |
| Ghép cửa sổ thật trong `--embed` | Chrome và Cốc Cốc trở thành cửa sổ con của vùng Qt. Chuyển mục 20 lần, đổi kích thước và trả cả hai về desktop khi thoát bình thường. Kiểm tra thêm cuộn, thu nhỏ và khôi phục cả hai vùng nhúng ở mức hiển thị Windows 125%. |
| Phát nền trong `--embed` | Phát tệp WAV cục bộ ở âm lượng 2% trong từng trình duyệt. Mức tín hiệu của phiên âm thanh Windows vẫn trên 0 trong 46 mẫu ở Chrome và 47 mẫu ở Cốc Cốc trong khoảng 3,6 giây sau khi chuyển sang mục khác. Chỉ đo phiên âm thanh của tiến trình thử. |
| Phát nền trong `--dock` | Với tệp WAV cục bộ, Windows ghi nhận tín hiệu riêng của phiên âm thanh trình duyệt cả khi đang chọn mục và sau khi chuyển sang trình duyệt còn lại. Trong khoảng 3,2 giây đo nền, Chrome có 36 mẫu tín hiệu và Cốc Cốc có 35 mẫu. |
| Buộc dừng WebManager | Trong `--embed`, cửa sổ đã ghép biến mất ở cả Chrome và Cốc Cốc. Tiến trình Chrome thử kết thúc, còn tiến trình Cốc Cốc thử vẫn tồn tại khi kiểm tra. Trong chế độ cửa sổ riêng (`--separate`), cả hai cửa sổ gốc vẫn mở sau khi buộc dừng WebManager và văn bản đang nhập còn nguyên trong trang thử. |
| Căn cửa sổ độc lập trong `--dock` | Đã chọn cửa sổ từ danh sách, chuyển mục, nhập, di chuyển, đổi kích thước, thu nhỏ rồi khôi phục trên Chrome và Cốc Cốc. Ứng dụng khác ở tiền cảnh vẫn nhận chuột. Hộp thoại chọn tệp trong Cốc Cốc mở và đóng bình thường. Khi thoát, cửa sổ được trả về vị trí và trạng thái gốc, kể cả Chrome ban đầu phóng to. Sau khi buộc dừng đúng tiến trình giao diện, cả hai cửa sổ giữ cùng `HWND` và văn bản đang nhập. [Microsoft SetWindowPos](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-setwindowpos) |
| Thêm cửa sổ khi mở app với lệnh mặc định | Chạy điểm vào Python không có tham số. Bấm **Thêm cửa sổ**, nháy đúp vào Cốc Cốc với hồ sơ tạm và kiểm tra trang xuất hiện dưới thanh tab. Đã nhập tiếng Việt, cuộn, kéo cửa sổ, vào và thoát `F11`. Khi đóng WebManager, cửa sổ Cốc Cốc còn mở và giữ văn bản đã nhập. Chạy lại với `--separate` đưa Cốc Cốc lên trước tại vị trí cũ. |
| Thanh cửa sổ | Thử một cửa sổ Cốc Cốc và hai cửa sổ Chrome. Kiểm tra thêm trùng, đổi thứ tự, `Ctrl+Tab` khi WebManager có focus, trình duyệt đóng từ bên ngoài và các cửa sổ nguồn còn lại vẫn ở desktop khi thoát. Kiểm tra bằng chuột thao tác kéo vùng trống để di chuyển WebManager và kéo tab để đổi thứ tự ở cả `--dock` lẫn chế độ cửa sổ riêng. Trình duyệt đi theo khi kéo cửa sổ ở chế độ `--dock`. |
| Giao thức Native Messaging | Các bài kiểm tra Python đạt, gồm đọc từng phần, khung lỗi, hai hồ sơ có cùng mã tab, vô hiệu hóa mã phiên cũ, chặn lệnh chọn sai cửa sổ và phản hồi popup sau khi app xử lý. |
| Kết nối và chọn tab thực tế | Extension gửi danh sách tab trong hai hồ sơ Chrome và một hồ sơ Cốc Cốc thử. Lệnh từ app chọn đúng tab mẫu trong từng hồ sơ, được xác nhận bằng tiêu đề cửa sổ Windows. Thử Cốc Cốc với đăng ký riêng và xác nhận nhãn **Cốc Cốc**. |
| Chọn tab trong cửa sổ đã ghép | Nút **Thêm tab này** trên Chrome gửi đúng cửa sổ nguồn. Hai tab của một hồ sơ dùng chung một vùng nhúng. Chọn đúng tab qua extension trong hai hồ sơ Chrome và một hồ sơ Cốc Cốc thử. Tệp âm thanh cục bộ làm chỉ báo phát âm thanh trên thanh tab cập nhật. Khi chuyển một tab sang cửa sổ khác, extension từ chối lệnh chọn dùng mã cửa sổ cũ và app bỏ mục đã hết hiệu lực. |
| Chọn tab trong `--dock` | Extension chọn đúng tab và WebManager căn đúng cửa sổ trong hai hồ sơ Chrome và một hồ sơ Cốc Cốc thử. Hai tab của cùng hồ sơ Chrome dùng chung một cửa sổ đã căn. Bấm mục trên thanh chung vẫn giữ focus tại WebManager cho đến khi tương tác với trình duyệt. |
| Mở lại và kết nối lại | Sau khi thoát bình thường, cả ba cửa sổ thử được trả về desktop. Mở lại app khôi phục kích thước và nhãn hồ sơ. Cả ba hồ sơ kết nối bằng mã phiên mới và app từ chối mã phiên cũ. |
| Kéo tab và mở trang mới | Kéo bằng chuột từ **Tab đang mở** vào thanh chung với hai hồ sơ Chrome và một hồ sơ Cốc Cốc. Kiểm tra biểu tượng trình duyệt, hai nhãn hồ sơ cho cùng một tiêu đề và tên miền trong chú thích tab. Sự kiện thả lặp lại chỉ tạo một mục. Mở một liên kết HTTP cục bộ và một tab trống trong hồ sơ Cốc Cốc được chỉ định, có xác nhận từ extension. |
| Kéo tab từ thanh tab gốc | Đã chạy thao tác kéo chuột bằng WinApp UI Automation từ thanh tab của cửa sổ thử vào WebManager. Cả Chrome lẫn Cốc Cốc đều không chuyển dữ liệu tab tới vùng nhận của app trong phép thử. Dùng **Tab đang mở** để kéo mục đã nhận diện. |
| Bản portable | Chạy `WebManager.exe` từ bản sao ngoài workspace có dấu cách trong đường dẫn. WinApp UI Automation xác nhận danh sách tab từ cả ba hồ sơ thử. Sau khi gỡ extension ở một hồ sơ thử và gỡ đăng ký host Chrome, các trang kiểm thử vẫn mở. Với `--embed`, đã nhập Unicode và thử toàn màn hình trang. Với `--dock`, đã thử nhập Unicode, cuộn và thoát `F11` trên Chrome. Chrome giữ văn bản khi buộc dừng app, được chọn lại sau khi mở app và trở về desktop khi bấm **Thoát**. Còn kiểm tra trên tài khoản hoặc máy Windows khác. |
| Portable và đăng ký native host | Bản sao trong thư mục có dấu tiếng Việt chạy với thư mục dữ liệu khởi động mới và `PATH` chỉ gồm thư mục Windows. App kết nối đủ ba hồ sơ thử qua native host đi kèm. Kiểm tra lỗi đăng ký bằng vùng registry cô lập. Khi Cốc Cốc trùng cấu hình, lệnh đăng ký đồng thời giữ nguyên manifest Chrome đang dùng và không tạo mục đăng ký Chrome mới nếu trước đó chưa có. |
| Chuyển thư mục bản portable | Đăng ký cả hai trình duyệt từ bản cũ dùng chung tệp cấu hình host, rồi đăng ký lại riêng Chrome từ bản ở thư mục mới. Sau khi tiến trình host của các hồ sơ thử kết nối lại, hai hồ sơ Chrome chạy tệp host ở thư mục mới, còn Cốc Cốc chạy tệp host ở thư mục gốc. Gỡ đăng ký Chrome giữ nguyên đăng ký Cốc Cốc và cả ba trang thử vẫn mở. |
| Nhập tiếng Việt | WinApp UI Automation nhập được văn bản Unicode tiếng Việt vào trang thử trong cửa sổ gốc. Sau khi sửa focus, cả hai trình duyệt nhận Unicode trong `--embed`. Trong `--dock`, gõ `Tieengs Vieetj` qua Telex của Windows và xác nhận cả hai trang nhận `Tiếng Việt`, mỗi trang ghi nhận hai lần bắt đầu và kết thúc nhập tổ hợp. Danh sách và bộ gõ đang dùng của Windows đã được khôi phục. |
| Tỉ lệ hiển thị | Với `--dock`, chuyển WebManager giữa màn hình chính 125% và màn hình bên trái lần lượt ở 100% và 150%. `GetDpiForWindow` xác nhận các giá trị 96, 120 và 144 DPI tương ứng. Cả hai trình duyệt giữ đúng vùng hiển thị, nhận bàn phím và trở lại vùng nội dung khi thoát toàn màn hình. Đã trả màn hình phụ về 125%. Với `--embed`, phép thử 100% và 150% dùng tỉ lệ Qt mô phỏng trên Windows 125%. |
| Toàn màn hình trang web trong `--embed` | Trước khi sửa, chế độ toàn màn hình làm cửa sổ trình duyệt vượt kích thước vùng nhúng, rồi lệch vị trí khi nhấn `Esc`. Sau khi sửa, vùng nhúng tự căn lại cả khi vào và thoát toàn màn hình trên Chrome và Cốc Cốc. Đã lặp lại ở cả hai tỉ lệ Qt mô phỏng. |
| Toàn màn hình trong `--dock` | Kiểm tra nút toàn màn hình của trang thử và phím `F11` trong cả hai trình duyệt. Trước khi sửa, WebManager vẫn gửi 18 lệnh đổi vị trí trong khoảng 1,7 giây khi trang đã toàn màn hình. Sau khi sửa, cả hai phép thử ghi nhận 0 lệnh đổi vị trí trong lúc toàn màn hình. Khi thoát, trình duyệt trở lại vùng nội dung. |
| Video YouTube công khai | Trong `--embed`, thời gian phát tiếp tục tăng khi chuyển mục ở cả hai trình duyệt trong phép thử tắt tiếng. Trong `--dock`, đã mở trang video công khai với hồ sơ tạm và đo âm thanh qua Windows. Chrome và Cốc Cốc đều có 35 mẫu tín hiệu trong khoảng 3,2 giây sau khi chuyển sang trình duyệt còn lại. [Video thử Big Buck Bunny của Blender](https://www.youtube.com/watch?v=YE7VzlLtp-4) |
| Gmail và Messenger | Chrome với hồ sơ tạm mở được trang đăng nhập Gmail và trang Messenger. Trong hai hồ sơ thử, hai tab mẫu cùng có tiêu đề **Gmail**. Sau khi gắn nhãn Công việc và Cá nhân, WebManager chọn đúng tab và đúng cửa sổ ở từng lượt chuyển. Tab mẫu **Messenger** cũng được chọn đúng trong hồ sơ Công việc. Còn thử trên các hồ sơ Gmail và Messenger đã đăng nhập. |
| Kiểm tra tự động | 23 bài kiểm tra Python đạt, gồm chọn tab theo hồ sơ, điều kiện chuyển focus, kiểm tra dữ liệu tên miền từ extension, tạm dừng căn cửa sổ toàn màn hình, bảo vệ đăng ký khi có xung đột và giữ đúng host khi chuyển riêng một trình duyệt sang thư mục mới. |

## Kịch bản demo bản portable

Mở `WebManager.exe`. Khi bấm một mục trên thanh chung, WebManager hiển thị cửa sổ trình duyệt tương ứng bên dưới thanh tab.

### Demo cửa sổ Chrome và Cốc Cốc

1. Mở một trang dễ nhận ra trong Chrome và một trang khác trong Cốc Cốc. Chẳng hạn, mở Messenger trong Chrome và YouTube trong Cốc Cốc nếu hai trang này đã sẵn sàng.
2. Trong WebManager, chọn **+ → Thêm cửa sổ…** và bấm vào cửa sổ Chrome. Lặp lại với Cốc Cốc. Thanh chung hiện hai mục có biểu tượng trình duyệt.
3. Kéo mục Cốc Cốc sang bên trái, rồi lần lượt chọn hai mục. Xác nhận đúng trang hiện trong vùng nội dung ở mỗi lượt chuyển.
4. Bấm chuột phải vào một mục và chọn **Bỏ khỏi thanh chung**. Mục biến mất khỏi WebManager và trang vẫn mở trong trình duyệt.

### Demo quản lý từng tab và hồ sơ

Trước khi chạy phần này, đăng ký native host và tải extension trong các hồ sơ dùng để demo. Xem mục **Tạo bản portable và kết nối extension** trong [README.md](../README.md).

1. Mở hai hồ sơ Chrome. Tạo một tab dễ nhận ra trong mỗi hồ sơ, có thể dùng hai tab Gmail nếu đã đăng nhập.
2. Trong từng hồ sơ, mở extension WebManager và bấm **Thêm tab này**. Nếu app hỏi cửa sổ nguồn, chọn cửa sổ của hồ sơ tương ứng. Dùng **Đổi nhãn…** trên thanh chung để đặt tên **Công việc** và **Cá nhân**.
3. Bấm từng mục trên thanh và xác nhận đúng tab, đúng hồ sơ. Chọn **+ → Thêm tab đang mở…** rồi kéo một tab khác từ danh sách đó lên thanh chung. Thả lại cùng mục để kiểm tra app vẫn giữ một mục duy nhất.
4. Chọn **+ → Mở tab mới…**, chọn hồ sơ **Công việc** và xác nhận tab trống mở ở hồ sơ đó. Xếp trình duyệt cạnh WebManager, kéo một liên kết HTTP hoặc HTTPS lên thanh chung và chọn **Cá nhân**. Liên kết mở trong hồ sơ đã chọn.

## Lặp lại các phép thử chính

1. Chạy test Python theo [README.md](../README.md). Dùng hồ sơ mới nếu muốn thử nhúng và buộc dừng app.
2. Mở Chrome và Cốc Cốc, thêm cửa sổ từ WebManager. Kiểm tra đổi thứ tự, đóng một cửa sổ từ trình duyệt và đưa lại một cửa sổ ra desktop.
3. Kết nối extension trong các hồ sơ đã chọn. Mở hai tab có cùng tiêu đề, gắn nhãn khác cho từng hồ sơ, rồi xác nhận thanh chung chọn đúng tab gốc. Thử ngắt kết nối một hồ sơ trước khi chọn lại.
4. Nếu thử tiếp chế độ `--embed`, kiểm tra âm thanh khi chuyển mục, gõ tiếng Việt, toàn màn hình và thay đổi DPI. Ghi kết quả theo trình duyệt và hồ sơ thử.
