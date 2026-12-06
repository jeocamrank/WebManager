# Cảnh chờ WebManager

Cảnh hiện tại dùng hai ảnh pixel chuyển thể từ ảnh tham chiếu của người dùng. Nền ban công hoàng hôn và chú chó đeo tai nghe được tạo riêng bằng ImageGen để Qt có thể giữ nền cố định, cho chú chó đung đưa và vẽ nốt nhạc theo vòng lặp. Hai lớp nằm trong `src/webmanager/ui/assets/`.

## Cảnh hồ thử nghiệm bằng PixelCore

Cảnh hồ lúc chạng vạng đã được dựng bằng PixelCore ở kích thước 320 × 180.

Nguồn dựng nằm ở `scene.js`. Skill PixelCore MIT được giữ trong `.agents/skills/pixelcore` tại commit `d6ed15e496217985402e6ef0f6c37bb6d35d7b42`. [Repo PixelCore](https://github.com/xikhar/pixelcore)

### Xuất lại cảnh hồ

Chạy từ thư mục gốc của repo với Node.js 22 trở lên và Chrome. Đặt biến môi trường `CHROME` thành đường dẫn tới Chrome nếu công cụ cần chỉ định trình duyệt.

```powershell
node .\.agents\skills\pixelcore\scripts\shot.mjs art/idle/index.html --out "$env:TEMP\webmanager-pixel-lake.png" --scale 1 --gpu swiftshader
node .\.agents\skills\pixelcore\scripts\serve.mjs --stop
```
