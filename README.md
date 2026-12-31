# PlatoRelay Bypass Discord Bot

Bot Discord bypass link PlatoRelay / Platoboost và lấy key tự động.

> **Version core:** 2.7.0 (tối ưu từ bản gốc 2.6.0)

## Tính năng

- Slash command `/bypass <url>` – bypass và trả key
- `/ping` – kiểm tra latency
- `/status` – xem số job đang chạy
- Rate-limit + cooldown theo user
- Chạy bypass trong thread pool (không block event loop)
- Fingerprint browser ngẫu nhiên + AES stream/meta giả lập hành vi người dùng

## Cấu trúc project

```
plato-bypass-bot/
├── bot/
│   └── main.py          # Discord bot (slash commands)
├── core/
│   ├── __init__.py
│   ├── bypass.py        # Logic bypass chính
│   ├── crypto.py        # generate_stream + get_meta (AES)
│   └── fingerprint.py   # Random browser fingerprint
├── .env.example
├── requirements.txt
└── README.md
```

## Cài đặt

### 1. Clone Repo

```bash
git clone https://github.com/nquangdung/Discord-Auto-Bypass-Delta.git
```
```bash
cd Discord-Auto-Bypass-Delta
```


### 2. Tạo virtualenv (khuyến nghị)

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate
```

### 3. Cài dependencies

```bash
pip install -r requirements.txt
```

### 4. Cấu hình môi trường

```bash
cp .env.example .env
```

Sửa file `.env`:

```env
DISCORD_TOKEN=your_bot_token_here
OWNER_IDS=123456789012345678
COOLDOWN_SECONDS=30
MAX_CONCURRENT=3
```

### 5. Tạo bot Discord

1. Vào [Discord Developer Portal](https://discord.com/developers/applications)
2. New Application → Bot → Reset Token → copy token
3. Bật **Message Content Intent** (nếu dùng prefix) và **Server Members Intent** nếu cần
4. OAuth2 → URL Generator → scopes: `bot`, `applications.commands`
5. Permissions: `Send Messages`, `Embed Links`, `Use Slash Commands`
6. Invite bot vào server

### 6. Chạy bot

```bash
python -m bot.main
```

hoặc

```bash
python bot/main.py
```

## Cách dùng

Trong Discord:

```
/bypass url:https://auth.platorelay.com/a?d=XXXXXXXX...
```

Bot sẽ reply bằng embed:

- 🔄 Đang bypass...
- ✅ Thành công → hiện key
- ❌ Thất bại → hiện lỗi

## Lưu ý quan trọng

- Tool này chỉ dành cho mục đích học tập / nghiên cứu.
- Việc bypass hệ thống monetization có thể vi phạm ToS của dịch vụ.
- Không lạm dụng, không spam request.
- Author gốc: archivistex  

## Tối ưu đã thực hiện so với bản gốc

| Hạng mục              | Thay đổi                                      |
|-----------------------|-----------------------------------------------|
| Cấu trúc              | Tách module rõ ràng (fingerprint / crypto / bypass) |
| Discord bot           | Slash commands + embed + rate limit           |
| Async                 | `run_in_executor` để không block event loop   |
| Config                | Dùng `.env` + `python-dotenv`                 |
| Logging               | Logging chuẩn thay vì print rải rác           |
| Type hints            | Thêm type annotation                          |
| Error handling        | Clean hơn, đóng session đúng cách             |
| Dead code             | Loại bỏ import / hàm không dùng               |

## License

Giấy phép GNU GENERAL PUBLIC LICENSE v3.0
