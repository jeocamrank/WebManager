# Cảnh chờ WebManager

Cảnh hồ lúc chạng vạng được dựng bằng PixelCore và xuất thành ảnh 320 × 180. Qt vẽ gợn nước và đom đóm theo vòng lặp 6 giây trên nền ảnh khi màn hình chờ hiện ra.

Nguồn dựng nằm ở `scene.js`. Skill PixelCore MIT được giữ trong `.agents/skills/pixelcore` tại commit `d6ed15e496217985402e6ef0f6c37bb6d35d7b42`. [Repo PixelCore](https://github.com/xikhar/pixelcore)

## Xuất lại cảnh

Chạy từ thư mục gốc của repo với Node.js 22 trở lên và Chrome. Đặt biến môi trường `CHROME` thành đường dẫn tới Chrome nếu công cụ cần chỉ định trình duyệt.

```powershell
node .\.agents\skills\pixelcore\scripts\shot.mjs art/idle/index.html --out src/webmanager/ui/assets/pixel-lake.png --scale 1 --gpu swiftshader
node .\.agents\skills\pixelcore\scripts\serve.mjs --stop
```
