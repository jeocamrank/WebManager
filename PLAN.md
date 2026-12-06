# Kế hoạch WebManager

WebManager là ứng dụng desktop Python cho Windows, gom các tab đang dùng trên **Chrome và Cốc Cốc** vào một thanh chung. Ví dụ, bạn có thể để YouTube phát nhạc trong Cốc Cốc, chuyển sang Messenger trong Chrome, rồi mở Gmail công việc hoặc Gmail cá nhân từ cùng một cửa sổ. Khi chọn tab, trang thật của trình duyệt tương ứng xuất hiện trong vùng nội dung bên dưới và nhận chuột, bàn phím như bình thường.

Đề xuất dùng **PySide6** làm giao diện và **Win32** để thử nhúng cửa sổ thật của trình duyệt. Sau khi phép thử đạt yêu cầu, thêm extension để WebManager quản lý được từng tab. Kế hoạch giả định bạn dùng Windows và muốn tiếp tục các phiên đang mở trong trình duyệt hiện tại.

[Kế hoạch triển khai](IMPLEMENTATION_PLAN.md) mô tả thứ tự thực hiện, cấu trúc thư mục theo từng mốc và các bước kiểm tra trước khi chuyển mốc.

## 1. Trải nghiệm mong muốn

```text
WebManager                                          [Thêm tab đang mở] [+]
[♫ YouTube · Cốc Cốc] [Messenger · Chrome] [Gmail · Việc] [Gmail · Cá nhân]
┌───────────────────────────────────────────────────────────────────────┐
│ Nội dung tương tác của tab đang chọn                                  │
└───────────────────────────────────────────────────────────────────────┘
```

- Mỗi mục trên thanh chung hiển thị tiêu đề trang, biểu tượng trình duyệt và tên hồ sơ khi cần phân biệt. Bấm vào mục nào thì hiển thị tab thật của mục đó. Biểu tượng loa cho biết tab đang phát âm thanh khi extension cung cấp được trạng thái.
- **Thêm tab đang mở** mở danh sách tab theo trình duyệt và hồ sơ đã kết nối. Bạn có thể kéo một mục từ danh sách đó lên thanh chung hoặc bấm **Thêm tab này** trong extension. Cả hai thao tác đều sử dụng tab hiện có. Nếu cửa sổ nguồn có nhiều tab, WebManager có thể ghép cả cửa sổ và cho chọn từng tab qua thanh chung. Việc tách riêng một tab ra cửa sổ riêng chỉ thực hiện khi bạn chọn rõ thao tác đó.
- Kéo các mục trên thanh chung để đổi thứ tự. Thứ tự này là bố cục của WebManager, độc lập với thứ tự trong Chrome và Cốc Cốc. Kéo một **liên kết** vào app là thao tác mở trang mới trong trình duyệt và hồ sơ bạn chọn.
- Kéo trực tiếp từ thanh tab gốc của Chrome hoặc Cốc Cốc sang WebManager là một mốc thử riêng. Chrome có sự kiện cho biết tab đã đổi cửa sổ và có thể từ chối thao tác chỉnh tab trong lúc đang kéo. Chỉ công bố hỗ trợ cách kéo này sau khi nhận diện đúng tab được thả và giữ được phiên đang chạy. [Tài liệu Tabs API của Chrome](https://developer.chrome.com/docs/extensions/reference/api/tabs)
- Menu của mục có **Bỏ khỏi thanh chung** và **Đưa cửa sổ ra ngoài**. Thao tác đầu bỏ một mục khỏi app, còn thao tác sau trả cả cửa sổ về desktop. Khi bỏ mục cuối cùng của một cửa sổ hoặc thoát WebManager bình thường, app trả cửa sổ đó về desktop để bạn tiếp tục dùng.

### Nhiều Gmail trong Chrome

Dùng hai hồ sơ Chrome, chẳng hạn **Công việc** và **Cá nhân**, rồi đăng nhập Gmail trong từng hồ sơ. WebManager lấy hồ sơ nguồn để gắn nhãn. Nếu bạn đang đăng nhập nhiều tài khoản Google trong một hồ sơ, vẫn có thể đưa các tab Gmail hiện tại lên thanh chung và đặt nhãn thủ công. Google có thể áp dụng tài khoản mặc định trong một số tình huống khi nhiều tài khoản dùng chung một hồ sơ. [Hồ sơ Chrome](https://support.google.com/chrome/answer/2364824) · [Đăng nhập nhiều tài khoản Google](https://support.google.com/accounts/answer/1721977)

## 2. Phương án kỹ thuật

| Phương án | Đáp ứng được | Giới hạn và vai trò |
| --- | --- | --- |
| **Nhúng cửa sổ thật bằng Win32** | Chrome và Cốc Cốc vẫn tải trang, chạy tiện ích và giữ phiên của hồ sơ nguồn. App hiển thị trực tiếp cửa sổ đó. | Windows ghép cả cửa sổ, nên bản đầu có thể còn thanh địa chỉ và thanh tab gốc ở dưới thanh của WebManager. Phải thử độ ổn định giữa hai tiến trình, nhất là bàn phím, DPI, toàn màn hình và trả cửa sổ về desktop. Đây là hướng chính. [Microsoft SetParent](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setparent) |
| **Extension quản lý từng tab** | Đọc danh sách, theo dõi tab mở hoặc đóng, chọn đúng tab và biết nó thuộc cửa sổ nào. | Kết hợp với Win32 để hiển thị trong app. Nếu nhúng lỗi, extension vẫn có thể mở đúng tab trong cửa sổ trình duyệt bên ngoài. [Tabs API](https://developer.chrome.com/docs/extensions/reference/api/tabs) · [Windows API](https://developer.chrome.com/docs/extensions/reference/api/windows) |
| **Tải lại trang bằng Qt WebEngine** | Dễ xây giao diện chỉ có một thanh tab và một vùng trang. | Dùng hồ sơ lưu trữ riêng của WebManager, nên cần mở lại trang và đăng nhập trong app. Một số luồng Google OAuth còn hạn chế trình duyệt nhúng. Hướng này chỉ phù hợp nếu chấp nhận dùng một trình duyệt riêng của app. [Qt WebEngine Profile](https://doc.qt.io/qtforpython-6/PySide6/QtWebEngineCore/QWebEngineProfile.html) · [Chính sách Google OAuth](https://developers.google.com/identity/protocols/oauth2/policies) |

### Các phần của ứng dụng

| Phần | Trách nhiệm |
| --- | --- |
| **Giao diện Python/PySide6** | `QTabBar` để chọn và kéo đổi thứ tự. `QStackedWidget` để hiển thị vùng chứa của cửa sổ đang dùng. Giữ nút điều hướng và thanh địa chỉ của trình duyệt trong bản đầu. [Qt QTabBar](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QTabBar.html) |
| **Lớp cửa sổ Windows** | Dùng Win32 qua `ctypes` để tìm cửa sổ cấp cao nhất, kiểm tra tiến trình và nhúng cửa sổ đã được chọn. Thử `QWindow.fromWinId()` và `QWidget.createWindowContainer()` cho vùng chứa Qt. Nếu cần kiểm soát khung cửa sổ và phục hồi trực tiếp, thử wrapper Win32 riêng rồi chọn một cơ chế quản lý cho mỗi cửa sổ. Qt ghi nhận giới hạn về focus và thứ tự hiển thị khi chứa cửa sổ ngoài. [EnumWindows](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumwindows) · [Qt QWindow](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QWindow.html) · [Qt QWidget](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QWidget.html) |
| **Extension và kết nối cục bộ** | Extension Manifest V3 dùng JavaScript, cài trong từng hồ sơ muốn quản lý. Extension Chrome gửi danh sách tab và nhận lệnh chọn tab qua Native Messaging tới một tiến trình host Python. Host chuyển thông điệp cho app desktop qua IPC cục bộ, ưu tiên named pipe giới hạn ở tài khoản Windows hiện tại. Cốc Cốc công bố hỗ trợ tiện ích từ Chrome Web Store. Cần kiểm tra riêng việc cài extension, đăng ký native host và gọi API trên bản Cốc Cốc thực tế. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [Tiện ích mở rộng Cốc Cốc](https://partner.coccoc.com/desktop/features) |

### Cách chọn tab và giữ đúng phiên

1. Extension đọc danh sách ban đầu bằng `tabs.query()` và theo dõi sự kiện tạo, cập nhật, đóng hoặc chuyển cửa sổ. Mỗi mục được nhận diện bằng kết nối hồ sơ, phiên hiện tại và `tabId`. `tabId` và `windowId` của extension là mã trong phiên trình duyệt. `HWND` là mã cửa sổ của Windows. Nếu extension khởi động lại hoặc ngắt kết nối, tải lại danh sách trước khi gửi lệnh tiếp theo. [Tabs API](https://developer.chrome.com/docs/extensions/reference/api/tabs) · [Windows API](https://developer.chrome.com/docs/extensions/reference/api/windows)
2. Khi ghép một cửa sổ lần đầu, đối chiếu `windowId` với `HWND`. Thử luồng người dùng bấm extension từ cửa sổ cần ghép để kiểm chứng `--parent-window`, rồi xác thực cửa sổ cấp cao nhất và tiến trình. Tài liệu Chrome cho biết giá trị này bằng `0` từ service worker. Khi không có đối chiếu chắc chắn, cho người dùng chọn và xác nhận cửa sổ. Hai cửa sổ Gmail có thể trùng tiêu đề. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [GetWindowThreadProcessId](https://learn.microsoft.com/en-us/windows/desktop/api/winuser/nf-winuser-getwindowthreadprocessid)
3. Khi chọn một mục trên thanh chung, app hiện đúng vùng chứa và gửi `tabs.update(tabId, { active: true })` cho extension của hồ sơ đó. Nhiều tab trong cùng một cửa sổ dùng chung một vùng chứa. Khi cần tách riêng tab, thử `windows.create({ tabId })` để chuyển tab đang mở trong cùng hồ sơ. Kiểm tra tác động tới video đang phát và trường hợp cửa sổ nguồn chỉ còn một tab. [Tabs API](https://developer.chrome.com/docs/extensions/reference/api/tabs) · [Windows API](https://developer.chrome.com/docs/extensions/reference/api/windows)
4. Trước khi nhúng, lưu trạng thái gốc của cửa sổ, gồm quan hệ cha hoặc owner nếu có, kiểu khung và vị trí. Nếu thao tác lỗi giữa chừng, khôi phục ngay. Khi tách hoặc thoát app, xác thực lại cửa sổ rồi trả về trạng thái ban đầu. Có bài thử riêng cho trường hợp app bị buộc dừng khi đang nhúng. [Microsoft SetParent](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setparent) · [SetWindowPlacement](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowplacement)

Chỉ cài extension cho hồ sơ người dùng chọn. Host chỉ nhận kết nối từ ID extension đã cấu hình và chỉ xử lý các lệnh quản lý tab đã định nghĩa. App lưu nhãn hồ sơ, cài đặt và bố cục do người dùng tạo. Phiên đăng nhập, cookie và mật khẩu nằm trong trình duyệt. Danh sách tab thường chỉ dùng trong phiên và được đọc lại khi kết nối. Nếu thêm tính năng ghim lâu dài, chỉ lưu địa chỉ các trang được chọn để ghim. Bản đầu bỏ qua cửa sổ ẩn danh. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [Tabs API](https://developer.chrome.com/docs/extensions/reference/api/tabs)

## 3. Lộ trình triển khai

| Mốc | Công việc | Điều kiện hoàn thành |
| --- | --- | --- |
| **1. Thử nhúng cửa sổ thật** | Tạo một cửa sổ PySide6 có hai mục, lần lượt ghép Cốc Cốc đang phát YouTube và Chrome đang mở một trang tương tác. Dùng hồ sơ thử để kiểm tra thoát cưỡng bức. Ghi phiên bản Windows và trình duyệt đã thử. | Hai trình duyệt hiển thị bên trong app. Gõ tiếng Việt, cuộn, đổi kích thước, đổi tab và phát nền đều dùng được. Tách hoặc thoát bình thường trả lại cả hai cửa sổ. Có kết quả phục hồi sau lỗi cho từng trình duyệt. |
| **2. Hoàn thiện quản lý cửa sổ** | Thêm danh sách cửa sổ để ghép, kéo đổi thứ tự, trả ra desktop và hiển thị trạng thái khi trình duyệt đóng. Trước khi có extension, một mục đại diện cho một cửa sổ thật. | Quản lý được một cửa sổ Cốc Cốc và ít nhất hai cửa sổ Chrome của hai hồ sơ. Mở hoặc đóng các cửa sổ từ desktop không làm app bị treo. |
| **3. Quản lý từng tab** | Kết nối extension với Chrome trước, sau đó kiểm tra trên Cốc Cốc. Liệt kê tab theo hồ sơ, cho kéo mục từ danh sách vào thanh chung, mở tab mới theo hồ sơ, đồng bộ tiêu đề và trạng thái phát âm thanh. | YouTube, Messenger và hai Gmail xuất hiện thành bốn mục riêng. Chọn mục nào hiển thị đúng trang đang chạy và đúng tài khoản. Cài lại kết nối hoặc mở lại trình duyệt không coi mã tab cũ là mã còn hiệu lực. |
| **4. Kiểm tra thao tác kéo từ trình duyệt** | Thử kéo trực tiếp một tab gốc vào vùng nhận của WebManager trên từng trình duyệt, đồng thời thử thả liên kết và hủy kéo. Giữ thao tác thêm qua danh sách hoặc extension cho các cấu hình chưa hỗ trợ. | Báo rõ thao tác nào chạy trên từng trình duyệt. Khi kéo tab thật thành công, còn đúng một bản tab và app hiển thị phiên đó. Khi hủy kéo, app không thêm mục hoặc mở trang mới. |
| **5. Đóng gói và chạy thử** | Đóng gói app và host cho Windows, hướng dẫn kết nối từng hồ sơ, thử trên máy có sẵn Chrome và Cốc Cốc. Kiểm tra cài và gỡ ở cấp người dùng. | App bật lại kết nối được và khi gỡ cài đặt vẫn mở được các hồ sơ trình duyệt như trước. Bản thử ghi rõ chức năng nào cần extension và trình duyệt nào hỗ trợ nhúng ổn định. |

Nếu mốc 1 gặp lỗi lặp lại như mất focus, tab đen, mất âm thanh, hoặc không phục hồi được cửa sổ sau lỗi, tắt nhúng cho trình duyệt gặp lỗi. Khi đó thanh chung vẫn có thể chọn tab thật và đưa cửa sổ nguồn lên trước, nhưng trải nghiệm hiển thị nội dung trong app của trình duyệt đó vẫn chưa đạt. Quyết định này cần có trước khi đầu tư vào thao tác kéo tab trực tiếp.

## 4. Kịch bản nghiệm thu

- **YouTube trên Cốc Cốc.** Bật một video và chuyển qua lại giữa Messenger và hai Gmail ít nhất 20 lần. Video tiến đúng thời gian, âm thanh tiếp tục phát và app không tải lại tab chỉ vì đổi mục. Kiểm tra cả khi tạm thu nhỏ WebManager.
- **Messenger trên Chrome.** Cuộn, nhập và sửa nội dung bằng bộ gõ tiếng Việt, gửi tin nhắn thử. Sau khi quay lại từ tab khác, hộp thoại và nội dung đang nhập vẫn dùng được. Thử thêm hộp chọn tệp hoặc liên kết mở cửa sổ riêng vì chúng có thể nằm ngoài vùng nhúng.
- **Hai Gmail trên hai hồ sơ Chrome.** Mở hai hộp thư cùng lúc, xác nhận danh tính bằng avatar hoặc tên tài khoản trong mỗi trang, rồi hoán đổi thứ tự trên thanh chung. Tạo hai tab cùng tiêu đề và xác nhận app vẫn chọn đúng hồ sơ.
- **Kéo thả.** Kéo tab từ danh sách vào giữa thanh chung, kéo tiếp để đổi thứ tự, rồi thử hủy thao tác. Kéo riêng một liên kết và xác nhận trình duyệt, hồ sơ đích trước khi mở. Nếu nhận kéo tab gốc, thử với YouTube đang phát và Gmail đang soạn thư để kiểm tra việc giữ trạng thái.
- **Cửa sổ và phục hồi.** Thử resize, toàn màn hình video, màn hình có tỉ lệ 100% và 150%, đóng trình duyệt từ ngoài app, ngắt extension, thoát WebManager và buộc dừng trên hồ sơ thử. Kiểm tra cửa sổ được trả hoặc có thể phục hồi, app không chọn nhầm tab và không tạo phiên trùng khi kết nối lại. [Microsoft về DPI trên Windows](https://learn.microsoft.com/en-us/windows/win32/hidpi/high-dpi-desktop-application-development-on-windows)

