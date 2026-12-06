# Kế hoạch triển khai WebManager

Mục tiêu của bản thử đầu tiên là mở WebManager bằng Python, chọn một cửa sổ Chrome và một cửa sổ Cốc Cốc đang chạy, chuyển qua lại giữa hai cửa sổ từ thanh chung, rồi trả chúng về desktop. Khi luồng này ổn định, mở rộng từng bước đến quản lý tab, hai hồ sơ Gmail và kéo thả. Phạm vi tính năng và các ví dụ sử dụng nằm trong [PLAN.md](PLAN.md).

Bản phát triển đã có điểm chạy và bản portable cho Windows. Chế độ mặc định đưa cửa sổ trình duyệt gốc lên trước. `--dock` thử căn cửa sổ độc lập vào vùng nội dung, còn `--embed` dùng để thử ghép cửa sổ con trong hồ sơ riêng. [Cách chạy](README.md) · [Kết quả kiểm thử](docs/windows-test-results.md)

## Cấu trúc dự án

Dùng một package Python dưới `src/` và giữ extension Chromium ở thư mục riêng vì hai phần có cách chạy và đóng gói khác nhau. Sơ đồ là cấu trúc dự kiến sau các mốc bên dưới. Mỗi thư mục xuất hiện khi có code hoặc tài liệu thực sự sử dụng nó. [Hướng dẫn cấu trúc `src` của PyPA](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)

```text
WebManager/
|-- PLAN.md
|-- IMPLEMENTATION_PLAN.md
|-- .agents/skills/webmanager-structure/SKILL.md
|-- pyproject.toml                     Mốc A, cấu hình package và phụ thuộc Python
|-- src/webmanager/
|   |-- __init__.py
|   |-- __main__.py                    Mốc A, điểm chạy ứng dụng
|   |-- ui/
|   |   `-- main_window.py             Mốc A, thanh tab và vùng nội dung PySide6
|   |-- windows/
|   |   |-- discovery.py               Mốc A, tìm và xác thực cửa sổ trình duyệt
|   |   |-- docking.py                 Mốc A, căn và trả cửa sổ trình duyệt độc lập
|   |   `-- embedding.py               Mốc A, ghép, đổi kích thước và trả cửa sổ
|   |-- workspace.py                   Mốc B, danh sách, thứ tự và mục đang chọn
|   |-- settings.py                    Mốc B, lưu tùy chọn và kích thước app
|   `-- bridge/
|       |-- protocol.py                Mốc C, định dạng và kiểm tra thông điệp
|       |-- host.py                    Mốc C, tiến trình Native Messaging
|       `-- server.py                  Mốc C, kết nối cục bộ phía desktop
|-- extension/
|   |-- manifest.json                  Mốc C, Manifest V3 và quyền cần dùng
|   `-- background.js                  Mốc C, đọc tab, nhận lệnh và gửi sự kiện
|-- tests/                             Test trạng thái, phục hồi và giao thức
|-- docs/
|   `-- windows-test-results.md        Kết quả thử nghiệm trên từng trình duyệt
`-- packaging/                         Mốc E, cấu hình đóng gói và đăng ký host
```

### Trách nhiệm và cách các phần gọi nhau

| Phần | Trách nhiệm |
| --- | --- |
| `__main__.py` và `ui/` | Khởi tạo ứng dụng, ghép thanh tab với vùng hiển thị và chuyển thao tác người dùng sang module phụ trách. Kết quả từ kết nối trình duyệt được chuyển về luồng giao diện Qt trước khi cập nhật widget. |
| `workspace.py` | Giữ danh sách mục, thứ tự và mục được chọn. Dùng dữ liệu Python thuần để kiểm tra đổi thứ tự, đóng và đổi phiên mà không cần mở cửa sổ. |
| `windows/` | Chứa thao tác với `HWND`, xác thực tiến trình, ghi trạng thái gốc, ghép và phục hồi. Mỗi cửa sổ đã ghép có một nơi quản lý vòng đời. Các mục tab cùng thuộc một cửa sổ dùng chung vùng chứa. |
| `bridge/` và `extension/` | Extension quản lý tab qua API trình duyệt. Host nhận thông điệp trình duyệt và chuyển qua IPC cục bộ. Phía desktop kiểm tra thông điệp và chuyển yêu cầu đến đúng kết nối hồ sơ. Native host có điểm chạy riêng để trình duyệt khởi động mà không mở giao diện Qt. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) |
| `settings.py` | Dùng `QSettings` cho kích thước cửa sổ, tùy chọn hiển thị và nhãn hồ sơ đã lưu. Mã kết nối, `tabId` và `HWND` chỉ tồn tại trong phiên. Sau khi mở lại app, đọc lại các tab đang chạy từ trình duyệt. [Qt QSettings](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QSettings.html) |

## Các mốc thực hiện

### A. Bản thử nhúng hai cửa sổ thật

- [x] **A1 · Tạo điểm chạy.** Khởi tạo `pyproject.toml`, dùng Python 3.12 x64 làm mốc thử và chốt phiên bản PySide6 sau khi kiểm tra cài đặt. Cài package ở chế độ phát triển bằng `python -m pip install -e .`. `python -m webmanager` mở được cửa sổ có thanh tab trống và nút chọn cửa sổ.
- [x] **A2 · Tìm đúng cửa sổ nguồn.** Liệt kê Chrome và Cốc Cốc đã mở. Hiển thị tên trình duyệt và tiêu đề để người dùng chọn. Kiểm tra lại `HWND` và tiến trình trước lúc ghép để xử lý cửa sổ vừa đóng hoặc vừa thay đổi.
- [x] **A3 · Ghép và hoàn tác.** Thử ghép một cửa sổ Chrome trước, rồi Cốc Cốc. Lưu trạng thái gốc trước khi thay đổi và phục hồi khi lỗi giữa chừng, khi bấm **Đưa cửa sổ ra ngoài** hoặc khi thoát app bình thường. Các tình huống buộc dừng được ghi riêng ở A4.
- [x] **A4 · Kiểm tra trên Windows thật.** Dùng hồ sơ thử của Chrome và Cốc Cốc để kiểm tra chuyển mục, nhập, cuộn, thu nhỏ, kích thước, toàn màn hình, phát nền và buộc dừng. Ghi kết quả theo trình duyệt trong [kết quả kiểm thử](docs/windows-test-results.md).
  - Trong `--embed`, đã thử mức hiển thị Windows 125% và bố cục Qt mô phỏng 100%, 150%. Đã sửa lệch khung khi vào và thoát toàn màn hình trang web. Cả hai trình duyệt phát tiếp tệp âm thanh cục bộ sau khi chuyển mục, xác nhận bằng mức tín hiệu Windows.
  - Trong `--dock`, Chrome và Cốc Cốc đã qua thử chuyển mục, bộ gõ Telex Windows, hộp thoại chọn tệp, thu nhỏ, khôi phục và di chuyển giữa màn hình 125% với màn hình 100% hoặc 150%. WebManager ngừng căn khi trình duyệt đang toàn màn hình và căn lại ngay khi thoát. Windows ghi nhận tín hiệu âm thanh của cả tệp thử lẫn YouTube sau khi chuyển mục. Thoát app bình thường trả vị trí và trạng thái cửa sổ gốc. Buộc dừng tiến trình giao diện giữ được cả hai cửa sổ và văn bản đang nhập.

**Qua mốc A** khi cả hai cửa sổ tương tác được, nhạc tiếp tục khi chuyển mục và cửa sổ trở về desktop sau thao tác tách hoặc thoát bình thường. Nếu trình duyệt nào có lỗi lặp lại hoặc chưa phục hồi được sau sự cố, ghi lại phiên bản và lỗi, rồi giữ chế độ đưa cửa sổ đó lên trước trong bản thử. Đánh dấu riêng phần hiển thị trong app còn thiếu để kiểm tra lại.

### B. Quản lý cửa sổ và bố cục

- [x] **B1 · Tạo trạng thái thanh chung.** Thêm `workspace.py` để quản lý thứ tự, mục đang chọn và việc bỏ một mục. Bản này có một mục cho mỗi cửa sổ đã chọn. Có bài thử thêm trùng và đổi thứ tự.
- [x] **B2 · Hoàn thiện các thao tác trên thanh.** Cho kéo đổi thứ tự, đổi nhãn hồ sơ, tách cửa sổ và dọn mục khi cửa sổ nguồn đã đóng. Khi bỏ mục cuối cùng thuộc một cửa sổ đã ghép, trả cửa sổ về desktop.
- [x] **B3 · Lưu tùy chọn và rà giao diện.** Kiểm tra giao diện ở hai kích thước cửa sổ, đổi mục bằng bàn phím và xác nhận kích thước cửa sổ cùng nhãn hồ sơ được khôi phục sau khi mở lại app.

**Qua mốc B** khi quản lý được một cửa sổ Cốc Cốc và hai cửa sổ Chrome của hai hồ sơ. Đổi thứ tự và trả một cửa sổ ra ngoài không đóng website nguồn.

### C. Quản lý từng tab qua extension

- [x] **C1 · Nối Chrome với app.** Tạo extension Manifest V3 và native host. Thiết lập kết nối IPC cục bộ ở phạm vi tài khoản Windows. Kiểm tra bắt tay, nhận danh sách tab và gửi lệnh chọn tab. Giữ stdout cho giao thức với trình duyệt. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- [x] **C2 · Đồng bộ tab và hồ sơ.** Đọc danh sách đầu phiên, sau đó đồng bộ khi mở, đóng, chuyển cửa sổ và đổi tiêu đề. Nhận diện tab bằng kết nối phiên và `tabId`. Sau khi kết nối lại, lấy danh sách mới và hết hiệu lực các mục cũ. Đã thử hai hồ sơ Chrome với trang mẫu. Gmail thật thuộc mốc E3.
- [x] **C3 · Chọn tab từ thanh chung.** Xác thực cửa sổ nguồn và đối chiếu `windowId` khi chọn tab. Popup xác nhận kết quả sau khi app xử lý. Kiểm tra hai tab dùng chung một cửa sổ Windows, chuyển qua lại giữa ba hồ sơ thử trong `--embed` và `--dock`, cùng chỉ báo phát âm thanh từ extension.
- [x] **C4 · Xác nhận hỗ trợ Cốc Cốc.** Kiểm tra extension, đăng ký native host riêng, nhận diện trình duyệt và lệnh chọn tab trên bản Cốc Cốc đã cài.

**Qua mốc C** khi chọn được Messenger và hai Gmail theo đúng hồ sơ Chrome ngay từ thanh chung. Kiểm tra cấp tab trên Cốc Cốc có kết quả riêng để biết YouTube đã điều khiển được ở cấp tab hay vẫn dùng ở cấp cửa sổ.

### D. Kéo thả và nối lại phiên

- [x] **D1 · Kéo mục đã nhận diện.** Cho kéo tab từ danh sách tab đang mở vào thanh chung và kéo đổi thứ tự. Thử thả cùng một mục hai lần, thanh chung giữ một bản.
- [x] **D2 · Kéo liên kết.** Cho thả liên kết HTTP hoặc HTTPS và chọn trình duyệt, hồ sơ đích trước khi mở. Nút **+** mở tab trống. Đã thử cả hai lệnh trên hồ sơ Cốc Cốc thử.
- [x] **D3 · Thử kéo tab gốc.** Chrome và Cốc Cốc đều chưa chuyển dữ liệu tab cho WebManager trong phép thử kéo thật. Luồng thêm tab hiện dùng danh sách hoặc nút trên extension. Bài thử giữ nguyên trạng thái phát nhạc và nội dung đang nhập sẽ áp dụng khi có cách nhận tab gốc.

**Qua mốc D** khi kéo nội bộ và kéo liên kết chạy ổn định. Ghi kết quả kéo tab gốc cho từng trình duyệt, gồm cả đường thêm tab qua danh sách khi cách kéo gốc chưa đạt.

### E. Đóng gói và chạy thử

- [x] **E1 · Tạo bản portable Windows.** Đóng gói ứng dụng và native host thành hai điểm chạy. Có script đăng ký và gỡ native host ở cấp người dùng.
- [ ] **E2 · Chạy thử ngoài môi trường phát triển.** Bản sao trong thư mục có dấu tiếng Việt đã chạy với `PATH` chỉ gồm thư mục Windows và kết nối đủ ba hồ sơ thử. Đã sửa trường hợp một đăng ký host xung đột làm đổi cấu hình còn lại. Bản portable `--dock` cũng mở lại sau khi bị buộc dừng và nhận lại cửa sổ Chrome thử còn nguyên nội dung nhập. Còn bước lặp lại trên tài khoản hoặc máy Windows khác. Máy Windows Home hiện tại thiếu Windows Sandbox. [Phiên bản Windows hỗ trợ Sandbox](https://learn.microsoft.com/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview)
- [ ] **E3 · Nghiệm thu thực tế.** YouTube công khai đã phát có tiếng trong `--dock` trên Chrome và Cốc Cốc, và âm thanh tiếp tục khi chuyển mục. Hai tab thử cùng tiêu đề **Gmail** vẫn mở đúng hồ sơ Công việc và Cá nhân. Đã thử chuyển sang tab mẫu **Messenger** trong hồ sơ Công việc. Còn nghiệm thu Gmail và Messenger trong các hồ sơ đã đăng nhập do người dùng chọn.

## Cách kiểm tra từng thay đổi

- **Logic Python.** Khi có `tests/`, chạy `python -m unittest discover -s tests -v`. Ưu tiên bài thử cho trường hợp đổi mục khi cửa sổ đóng, khôi phục khi ghép lỗi một phần và phản hồi từ kết nối đã hết phiên.
- **Giao thức.** Dùng dữ liệu mẫu để kiểm tra thông điệp thiếu trường, khung dữ liệu lỗi và hai hồ sơ có cùng `tabId`. Kiểm tra ngắt kết nối rồi kết nối lại trên Chrome trước khi mở rộng sang Cốc Cốc.
- **Cửa sổ thật.** Dùng `$winapp-ui-automation` để kiểm tra trạng thái, điều hướng bàn phím và kéo thả khi có desktop tương tác. Dùng quan sát trực tiếp để xác nhận âm thanh nền, bộ gõ tiếng Việt, phát video toàn màn hình và phục hồi sau lỗi. [Microsoft UI Automation](https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/ui-automation)
- **Cấu trúc.** Dùng `$webmanager-structure` khi tạo module, dời file hoặc thêm một luồng chạy. Dùng `$ponytail` để chọn thay đổi nhỏ nhất vẫn hoàn thành phần việc. Mỗi lượt triển khai kết thúc bằng một luồng chạy được hoặc một kết quả thử đủ rõ để quyết định bước sau.
