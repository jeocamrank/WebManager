# Cảnh chờ WebManager

Cảnh ban công dùng ảnh nền và bảng sprite trong `src/webmanager/ui/assets/`. Chú chó khép mắt, gật đầu hai nhịp trong mỗi vòng, vai theo sau nhẹ và bàn chân nhịp trễ hơn. Phần hông và máy cassette giữ nguyên vị trí trên bậu đá. Qt phát 72 khung ở 25 khung/giây.

## Xuất lại bảng sprite

`listener-neutral.png` là tư thế gốc tạo bằng ImageGen. Yêu cầu tạo ảnh là giữ bố cục và nét pixel của chú chó cũ, khép mắt, thả lỏng vai, mỉm cười nhẹ và giữ hai bàn chân tách nhau trên nền trong suốt. Script tạo 12 cột × 6 hàng, mỗi ô 176 × 192 pixel. Chạy từ gốc repo với Python có Pillow và NumPy để xuất lại bảng sprite.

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
