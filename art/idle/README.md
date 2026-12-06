# Cảnh chờ WebManager

Cảnh ban công dùng ảnh nền và bảng sprite trong `src/webmanager/ui/assets/`. Chú chó giữ khuôn mặt từ cảnh ban đầu. Đầu gật nhẹ hai nhịp, vai và bàn chân theo sau. Phần hông và máy cassette tựa trên bậu đá. Qt phát 72 khung ở 25 khung/giây và lấy mẫu mượt khi phóng to.

## Xuất lại bảng sprite

`listener-neutral.png` là ảnh chú chó gốc tạo bằng ImageGen. Script tạo 12 cột × 6 hàng, mỗi ô 352 × 384 pixel và được hiển thị trong vùng thiết kế 176 × 192. Script dịch chuyển cả khuôn mặt cùng tai nghe, nội suy vùng cổ và chuyển động từng bàn chân. Chạy từ gốc repo với Python có Pillow để xuất lại bảng sprite.

```powershell
python art/idle/bake_listener.py
```

## Cảnh hồ thử nghiệm bằng PixelCore

Cảnh hồ lúc chạng vạng đã được dựng bằng PixelCore ở kích thước 320 × 180.

Nguồn dựng nằm ở `scene.js`. Skill PixelCore MIT được giữ trong `.agents/skills/pixelcore` tại commit `d6ed15e496217985402e6ef0f6c37bb6d35d7b42`. [Repo PixelCore](https://github.com/xikhar/pixelcore)

### Xuất lại cảnh hồ

Chạy từ thư mục gốc của repo với Node.js 22 trở lên và Chrome. Đặt biến môi trường `CHROME` thành đường dẫn tới Chrome nếu công cụ cần chỉ định trình duyệt.

```powershell
node .\.agents\skills\pixelcore\scripts\shot.mjs art/idle/index.html --out "$env:TEMP\webmanager-pixel-lake.png" --scale 1 --gpu swiftshader
node .\.agents\skills\pixelcore\scripts\serve.mjs --stop
```
