# Quy trình Git của WebManager

- Với mỗi yêu cầu sửa hoặc thêm mã nguồn, tạo một nhánh riêng từ `main` trước khi chỉnh sửa. Dùng nhánh đích khác nếu người dùng chỉ định.
- Chạy các kiểm tra liên quan, commit những thay đổi thuộc yêu cầu rồi merge nhánh vào nhánh đích cục bộ. Giữ các thay đổi ngoài phạm vi và lịch sử của người dùng.
- Chỉ push lên remote khi người dùng yêu cầu.
