# Portfolio Chatbot — Le Quoc An

Portfolio website + chatbot AI có auto-update nội dung từ GitHub, prompt caching, đặt lịch qua Cal.com, hỗ trợ song ngữ VI/EN.

**Stack:** FastAPI · Anthropic Claude Haiku 4.5 · Cal.com v2 · Gmail SMTP · GitHub raw fetch

---

## 🚀 Chạy nhanh (dev local)

### Lần đầu — setup venv (~3 phút)

```powershell
# từ thư mục gốc repo
py -3.12 -m venv venv_new
.\venv_new\Scripts\Activate.ps1
pip install -r backend\requirements.txt
copy .env.example .env   # rồi điền key thật vào .env
```

### Mỗi lần chạy backend

```powershell
# từ thư mục gốc repo
.\venv_new\Scripts\Activate.ps1
cd backend
uvicorn main:app --reload --port 8000
```

Backend TỰ đọc `.env` (nhờ `python-dotenv`), không cần load env thủ công.

### Truy cập

- **Portfolio + chatbot:** <http://localhost:8000/>
- **Health check:** <http://localhost:8000/health>
- **Reload knowledge thủ công:** `POST http://localhost:8000/admin/reload-knowledge?key=$RELOAD_KEY`

---

## 📁 Cấu trúc file

```
nop_cty/
├── backend/
│   ├── main.py                 # FastAPI app: /api/chat, /api/send-otp, /admin/reload-knowledge, /api/github-webhook
│   ├── github_fetcher.py       # Fetch nội dung từ repo data_source, cache 10 phút
│   ├── requirements.txt
│   ├── Dockerfile              # python:3.12-slim → uvicorn :8000
│   └── .dockerignore
├── nginx/
│   ├── nginx.conf              # Serve static + proxy /api/ (tắt buffering cho SSE)
│   └── Dockerfile              # nginx:alpine + copy HTML/ảnh vào image
├── portfolio_lequocan.html     # Frontend đơn file, song ngữ VI/EN (HTML + CSS + JS inline)
├── mat_quocan.jpg              # Avatar — được HTML và nginx/Dockerfile tham chiếu
├── docker-compose.yml          # 2 service: backend + nginx (:80)
├── build-push.ps1              # Build + push image lên Docker Hub
├── .env.example                # Mẫu env vars — copy thành .env rồi điền
└── README.md
```

> `.env`, `venv_new/` và các file ghi chú nội bộ nằm trong `.gitignore` — chỉ tồn tại ở máy local.

---

## 🔑 Env vars trong `.env`

| Biến | Bắt buộc? | Mô tả |
|---|---|---|
| `ANTHROPIC_API_KEY` | ✅ | Key từ <https://console.anthropic.com/settings/keys>, format `sk-ant-api03-...` (108 chars) |
| `MODEL` | Không | Default `claude-haiku-4-5-20251001` |
| `CAL_API_KEY` | ✅ | Cal.com v2 API key |
| `CAL_EVENT_TYPE_ID` | ✅ | ID event type trong Cal.com |
| `GMAIL_SENDER` | ✅ | Email gửi OTP (VD `anquoc071@gmail.com`) |
| `GMAIL_APP_PASSWORD` | ✅ | Gmail App Password (16 chars, KHÔNG phải password thường) |
| `DISCORD_WEBHOOK_URL` | Không | Log user messages sang Discord |
| `RELOAD_KEY` | Không | Bảo vệ endpoint `/admin/reload-knowledge`. Sinh: `openssl rand -hex 32` |
| `GITHUB_WEBHOOK_SECRET` | Không | Verify GitHub webhook. Sinh: `openssl rand -hex 32` |

---

## 🏗 Kiến trúc knowledge base

Nội dung portfolio (dự án, skill, personal, booking flow) nằm ở repo public **`quyda2004/data_source`**, không nhét vào code.

### Cách hoạt động

1. **Startup:** backend fetch `personal.md` + `booking-flow.md` + `index.json` → gộp thành `_STATIC_KNOWLEDGE` (~7-8K token) → nhét vào system prompt với `cache_control: ephemeral` để cache Anthropic hoạt động.

2. **Câu hỏi sâu:** LLM gọi 1 trong 3 tool:
   - `get_project_meta(project_id)` → fetch mô tả 1 dự án từ `meta-all.md`
   - `get_project_chunk(project_id, chunk_name)` → fetch chi tiết chunk-level từ `projects/<id>/full/<chunk>.md`
   - `find_skill_evidence(skill_query)` → fetch skill kèm link source code từ `skill-detail.md`

3. **Prompt cache:** từ tin thứ 2 trong conversation, cache_read ~8K token → giảm ~90% chi phí input.

### Số LLM call ước lượng

| Loại câu | # LLM call |
|---|---|
| Chào, hỏi personal/education/contact | 1 |
| List 6 dự án | 1 |
| Kể sơ 1 dự án | 2 |
| Kỹ thuật sâu 1 chunk dự án | 3 |
| Booking flow đầy đủ (4 turn user) | 5-6 |

---

## 🔄 Update nội dung (KHÔNG cần redeploy)

### Thêm dự án mới

Trên repo `quyda2004/data_source`:
1. Thêm entry vào `index.json`
2. Thêm section vào `meta-all.md`
3. Tạo `projects/<id>/full-index.md` + `projects/<id>/full/<chunk>.md`
4. (optional) Update `skills-map.md`, `skill-detail.md`
5. **Push** — nếu đã setup webhook thì auto reload trong 1-3s

### Reload thủ công (nếu chưa setup webhook)

```powershell
$key = $env:RELOAD_KEY
curl -X POST "http://localhost:8000/admin/reload-knowledge?key=$key"
```

### Setup GitHub webhook (1 lần)

Vào <https://github.com/quyda2004/data_source/settings/hooks> → **Add webhook**:
- **Payload URL:** `https://<domain-production>/api/github-webhook`
- **Content type:** `application/json`
- **Secret:** giá trị `GITHUB_WEBHOOK_SECRET` trong `.env`
- **Events:** ✓ Just the push event

---

## 🌐 Song ngữ VI/EN

Frontend dùng **Approach B** — mỗi text có `<span data-lang="en">` và `<span data-lang="vi">`, CSS toggle theo `body.lang-vi`.

- **Nút VI/EN** ở navbar top-left cạnh logo
- Default: **EN**
- Persist vào `localStorage` (`portfolio_chat_lang`)
- Chatbot cũng đổi theo (title, sub, greeting, gợi ý)
- **LLM tự phản hồi đúng ngôn ngữ** user gõ (rule "match user's language" trong system prompt)

---

## 📱 Chatbot flow

### Widget markers (LLM output → frontend parse)

Backend prompt yêu cầu LLM output 2 HTML comment marker:

| Marker | Frontend action |
|---|---|
| `<!--WIDGET:SEND_OTP email="..."-->` | Hiện nút **Gửi mã** với email đó |
| `<!--WIDGET:INPUT_OTP-->` | Hiện widget nhập 6 số OTP |

Frontend **strip marker** trước khi hiển thị (invisible với user).

### Booking flow

1. User: "muốn đặt lịch với An"
2. LLM hỏi họ tên + email + thời gian
3. LLM nhắc lại email + xác nhận
4. LLM output marker `SEND_OTP` → hiện nút Gửi mã
5. User bấm nút → frontend gọi `/api/send-otp` → Gmail SMTP gửi mã 6 số
6. Widget nhập mã hiện lên
7. User nhập → LLM gọi `verify_otp` → nếu OK → `create_booking`
8. Cal.com trả UID booking + Gmail gửi mail xác nhận

**Server enforce** OTP verified trong 120s trước khi cho `create_booking` chạy — không bypass được.

---

## 🐛 Troubleshooting

### `401 invalid x-api-key` khi chat

Key trong `.env` sai/revoke. Kiểm tra:
- Length **108 chars**
- Prefix `sk-ant-api03-`
- Còn Active trong <https://console.anthropic.com/settings/keys>

Update `.env` → **Ctrl+C uvicorn + restart** (env vars chỉ load lúc process start).

### Backend load key CŨ dù đã sửa `.env`

Windows user environment có thể có sẵn `ANTHROPIC_API_KEY` cũ shadow `.env`. Fix đã có: code dùng `load_dotenv(..., override=True)`.

### `static_kb_size = 0`

GitHub fetch fail. Kiểm tra:
- Kết nối internet
- Repo `quyda2004/data_source` còn public
- Log uvicorn xem lỗi `[github_fetcher] fetch fail`

### Prompt cache không ăn (`cache_read = 0` mãi)

Prefix < 4096 token → Haiku không cache. Check `static_kb_size` phải > ~5000 chars (~1500 token) để chắc chắn qua ngưỡng.

### Nút "Gửi mã" không hiện khi đặt lịch

LLM không output marker `SEND_OTP`. Kiểm tra:
- File `booking-flow.md` trên repo `data_source` có đủ marker ở bước 3, 6b, 8 chưa
- Reload knowledge sau khi push: `curl -X POST ".../admin/reload-knowledge?key=$RELOAD_KEY"`

### OTP hết hạn không hiện lại nút Gửi mã

LLM phân biệt error message của `verify_otp`:
- `"không đúng"` → marker `INPUT_OTP` (retry nhập)
- `"không tồn tại"` / `"hết hạn"` → marker `SEND_OTP` (nút gửi mới)

Nếu marker sai, sửa `booking-flow.md` trên repo `data_source` rồi reload knowledge.

---

## 📊 Chi phí ước lượng (Haiku 4.5)

| Thành phần | Đơn giá |
|---|---|
| Input (không cache) | $1 / 1M token |
| Cache write | $1.25 / 1M token |
| Cache read | $0.10 / 1M token (giảm 90%) |
| Output | $5 / 1M token |

Conversation 5 turn thực tế: **~$0.017 ≈ 425 VND**. 100 conv/ngày ≈ **1M VND/tháng**.

---

## 🐳 Deploy production (Docker)

```bash
docker compose build backend
docker compose up -d
```

Nginx serve tại port 80/443, proxy `/api/*` sang backend port 8000.

Cấu hình nginx: `nginx/nginx.conf` (đã có).

**Lưu ý:** image nginx copy sẵn `portfolio_lequocan.html` + `mat_quocan.jpg` vào trong image — sửa frontend là phải rebuild image nginx, không chỉ backend.

### Push lên Docker Hub

```powershell
.\build-push.ps1
```

Trên server: copy `docker-compose.yml` + `.env` lên, rồi `docker compose pull && docker compose up -d`.

---

## ⚠️ Lưu ý bảo mật

- **KHÔNG commit `.env`** — chứa API keys, Gmail password. Dùng `.env.example` làm mẫu.
- **KHÔNG hardcode API key** trong code — luôn đọc từ env var
- **OTP lưu in-memory** — backend restart mất hết OTP đang chờ. Nếu scale nhiều worker, chuyển sang Redis
- **Cal.com booking UID public trong email** — hiện tại ai có UID đều cancel/reschedule được. Cần OTP verify email owner trước (phase sau)
