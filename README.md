# Onyx Community Welcome Bot

Bot tự gửi tin nhắn chào mừng khi có thành viên mới: banner Onyx động ở trên, toàn bộ thông tin là chữ bên dưới.

## Cài đặt Discord

1. Trong Discord Developer Portal → **Bot**, bật **Server Members Intent**.
2. Mời bot vào Discord Onyx với các quyền: View Channel, Send Messages, Attach Files, Use Application Commands.
3. Bật Developer Mode trong Discord, copy ID kênh welcome và ID server của Onyx.

## Variables

```env
DISCORD_TOKEN=TOKEN_CUA_BOT
WELCOME_CHANNEL_ID=ID_KENH_WELCOME
TEST_GUILD_ID=ID_SERVER
TIMEZONE=Asia/Ho_Chi_Minh
DEFAULT_NATIONALITY=VIETNAM
SERVER_STATUS=NEWBIE
BANNER_URL=
```

- `BANNER_URL` để trống: bot tự đính kèm `assets/onyx_banner.gif`. Điền link ảnh/GIF thì bot dùng link đó, không phải tải file lên mỗi lần có người vào.
- Không đưa `.env` hoặc token thật lên GitHub.

## Railway

1. Upload toàn bộ file trong thư mục này lên root của GitHub repository.
2. Railway → **New Project** → **Deploy from GitHub Repo**.
3. Thêm Variables ở trên rồi Redeploy.

## Windows VPS

1. Cài Python 3.11 hoặc 3.12, chạy `setup.bat`.
2. Điền `.env`, chạy `start.bat`.

## Test

Gõ `/testwelcome` trong server (cần quyền **Manage Server**). Chỉ bạn nhìn thấy kết quả.

## Tùy chỉnh

- Banner: thay `assets/onyx_banner.gif` (giữ nguyên tên, nên dưới 10 MB).
- Nội dung chữ, tên server, màu viền: `bot.py`.
