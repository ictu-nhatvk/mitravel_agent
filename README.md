# 🌍 MiTravel Agent

> **Đề tài Đồ án Tốt nghiệp:**  
> *Xây dựng AI Agent đa nhiệm: Tự động hóa lập lịch trình và tối ưu chi phí du lịch*

---

## Mục lục

- [1. Giới thiệu](#1-giới-thiệu)
- [2. Kiến trúc hệ thống](#2-kiến-trúc-hệ-thống)
- [3. Yêu cầu phần mềm](#3-yêu-cầu-phần-mềm)
- [4. Hướng dẫn cài đặt từng bước](#4-hướng-dẫn-cài-đặt-từng-bước)
- [5. Kiểm tra hệ thống](#5-kiểm-tra-hệ-thống)
- [6. Hướng dẫn sử dụng Admin UI](#6-hướng-dẫn-sử-dụng-admin-ui)
- [7. Cấu hình Agent du lịch](#7-cấu-hình-agent-du-lịch)
- [8. Tạo Custom Tools](#8-tạo-custom-tools)
- [9. Upload Knowledge Base (RAG)](#9-upload-knowledge-base-rag)
- [10. Tích hợp Frontend Next.js](#10-tích-hợp-frontend-nextjs)
- [11. API Reference](#11-api-reference)
- [12. Lệnh Docker thường dùng](#12-lệnh-docker-thường-dùng)
- [13. Xử lý lỗi thường gặp](#13-xử-lý-lỗi-thường-gặp)
- [14. Cấu trúc thư mục](#14-cấu-trúc-thư-mục)

---

## 1. Giới thiệu

**MiTravel Agent** là hệ thống AI Agent chuyên biệt cho du lịch, được xây dựng trên nền tảng Miagent (headless backend). Hệ thống gồm 4 thành phần cốt lõi:

| Thành phần | Mô tả |
|---|---|
| **Agent Engine (ReAct)** | Vòng lặp suy luận Thought → Action → Observation |
| **Tools** | Tool_Flight_Search, Tool_Hotel_Search, Tool_Weather |
| **RAG Knowledge Base** | Cẩm nang du lịch Việt Nam (từ file Markdown) |
| **Generative UI** | Frontend Next.js render UI động (Flight Card, Hotel Card, Timeline) |

---

## 2. Kiến trúc hệ thống

```
┌─────────────────────────────────────────────────────────────────┐
│                    MITRAVEL AGENT SYSTEM                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌─────────────┐    ┌──────────────┐    ┌─────────────┐       │
│   │  Frontend   │───▶│ Backend API  │───▶│ PostgreSQL  │       │
│   │  (Next.js)  │    │   (Flask)    │    │  Port 5432  │       │
│   │  Port 3000  │    │  Port 5001   │    └─────────────┘       │
│   └─────────────┘    └──────┬───────┘                          │
│                             │                                   │
│              ┌──────────────┼──────────────┐                    │
│              ▼              ▼              ▼                    │
│      ┌─────────────┐ ┌─────────────┐ ┌─────────────┐          │
│      │    Redis    │ │  Weaviate   │ │   Worker    │          │
│      │   (Cache)   │ │ (Vector DB) │ │  (Celery)   │          │
│      │  Port 6379  │ │  Port 8080  │ │  Indexing   │          │
│      └─────────────┘ └─────────────┘ └─────────────┘          │
│                                                                 │
│   ┌─────────────────────────────────────────────────────┐      │
│   │  Custom Tools:                                       │      │
│   │  🛫 Tool_Flight_Search  (SerpAPI)                   │      │
│   │  🏨 Tool_Hotel_Search   (DB nội bộ)                 │      │
│   │  🌤️ Tool_Weather        (OpenWeather API)           │      │
│   └─────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

**Luồng hoạt động:**
1. User gửi yêu cầu từ Frontend: *"Lên lịch đi Đà Nẵng 3 ngày, ngân sách 5 triệu"*
2. Frontend gọi `POST /v1/chat-messages` (streaming)
3. Backend API kích hoạt Agent Engine (ReAct loop)
4. Agent suy luận (Thought) → quyết định gọi Tool (Action) → nhận kết quả (Observation)
5. Lặp lại 3-5 vòng → trả ra Final Answer dạng JSON có cấu trúc
6. Frontend nhận SSE stream → render Generative UI (Flight Card, Hotel Card, Timeline)

---

## 3. Yêu cầu phần mềm

| Phần mềm | Phiên bản | Tải về |
|---|---|---|
| **Docker Desktop** | 4.0+ | https://www.docker.com/products/docker-desktop/ |
| **Git** | 2.0+ | https://git-scm.com/ |
| **Node.js** (cho Frontend) | 18+ | https://nodejs.org/ |

### Kiểm tra đã cài chưa:

```powershell
docker --version           # Docker version 24.x.x
docker compose version     # Docker Compose version v2.x.x
git --version              # git version 2.x.x
node --version             # v18.x.x hoặc v20.x.x
```

> **Quan trọng:** Phải mở Docker Desktop và đợi nó chạy xong (icon Docker trên taskbar không còn animation) trước khi chạy các lệnh Docker.

---

## 4. Hướng dẫn cài đặt từng bước

### Bước 1: Mở Terminal, vào thư mục docker

```powershell
cd C:\AHT_Project\mitravel_agent\docker
```

### Bước 2: Build Docker Image cho API

```powershell
docker build -t mitravel-api ../api
```

> **Giải thích:** Lệnh này đọc file `api/Dockerfile`, cài đặt Python 3.10 + tất cả thư viện cần thiết, và đóng gói thành 1 image tên `mitravel-api`.  
> ⏱️ **Thời gian:** Lần đầu ~5-10 phút (tải dependencies). Lần sau nhanh hơn nhờ cache.

### Bước 3: Khởi động toàn bộ hệ thống

```powershell
docker compose up -d
```

> **Giải thích:**
> - `up` = Tạo và khởi động containers
> - `-d` = Chạy nền (detached mode), không chiếm terminal
> - Docker sẽ tự khởi động 7 services: db, redis, weaviate, sandbox, ssrf_proxy, api, worker, beat

### Bước 4: Theo dõi quá trình khởi động

```powershell
# Xem logs realtime (Ctrl+C để thoát)
docker compose logs -f api
```

**Chờ đến khi thấy dòng này:**
```
Running migrations
...
[INFO] Listening at: http://0.0.0.0:5001
```

→ Hệ thống đã sẵn sàng!

### Bước 5: Kiểm tra nhanh

```powershell
curl http://localhost:5001/v1
```

**Kết quả mong đợi:**
```json
{"welcome": "Dify OpenAPI", "api_version": "v1", "server_version": "..."}
```

---

## 5. Kiểm tra hệ thống

### Xem tất cả containers đang chạy:

```powershell
docker compose ps
```

**Kết quả mong đợi (tất cả phải "Up"):**

| Name | Status | Ports |
|------|--------|-------|
| mitravel-db | Up (healthy) | 0.0.0.0:5432→5432 |
| mitravel-redis | Up | 0.0.0.0:6379→6379 |
| mitravel-weaviate | Up | 0.0.0.0:8080→8080 |
| mitravel-sandbox | Up | |
| mitravel-ssrf-proxy | Up | |
| mitravel-api | Up | 0.0.0.0:5001→5001 |
| mitravel-worker | Up | |
| mitravel-beat | Up | |

### Bảng tóm tắt các Port:

| Service | Port | URL truy cập | Dùng để |
|---------|------|-------------|---------|
| API Backend | 5001 | http://localhost:5001 | Frontend gọi API |
| PostgreSQL | 5432 | localhost:5432 | Kết nối DB (DBeaver/pgAdmin) |
| Redis | 6379 | localhost:6379 | Debug cache |
| Weaviate | 8080 | http://localhost:8080 | Xem vector data |

---

## 6. Hướng dẫn sử dụng Admin UI

Admin UI là giao diện quản trị gốc của hệ thống, dùng để:
- Tạo tài khoản, quản lý user
- Tạo Agent App
- Cấu hình LLM model (GPT-4, Claude, v.v.)
- Quản lý Tools, Knowledge Base

### 6.1. Truy cập Admin UI

Mở trình duyệt: **http://localhost:5001/console**

### 6.2. Tạo tài khoản Admin lần đầu

- Email: nhập email của bạn
- Password: `MiTravel@2024` (đã cấu hình trong `.env.api`)

### 6.3. Cấu hình Model Provider (Bắt buộc!)

Sau khi đăng nhập:
1. Vào **Settings** → **Model Provider**
2. Chọn provider (VD: OpenAI, Anthropic, Google, v.v.)
3. Nhập API Key
4. Chọn model mặc định (VD: `gpt-4o-mini` hoặc `claude-3-haiku`)

> **Lưu ý:** Bạn CẦN có API Key của ít nhất 1 LLM provider để Agent hoạt động.  
> Gợi ý: Dùng `gpt-4o-mini` của OpenAI (rẻ nhất, đủ mạnh cho demo đồ án).

---

## 7. Cấu hình Agent du lịch

### 7.1. Tạo App mới

1. **Dashboard** → **Create App** → **Agent Chat**
2. Đặt tên: `MiTravel Agent`
3. Chọn **Agent Mode**: `ReAct` (Chain of Thought)

### 7.2. Thiết lập System Prompt

Trong phần **Instructions**, paste nội dung sau:

```
Bạn là MiTravel Agent, một trợ lý lập kế hoạch du lịch thông minh cho người Việt Nam.

## NHIỆM VỤ
Nhận yêu cầu du lịch từ người dùng (điểm đến, ngân sách, số ngày), phân tích và tự động lên lịch trình tối ưu chi phí.

## QUY TRÌNH LÀM VIỆC
1. Phân tích yêu cầu: Xác định điểm đến, thời gian, ngân sách, số người.
2. Tìm chuyến bay: Gọi Tool_Flight_Search để tìm vé máy bay phù hợp.
3. Tìm khách sạn: Gọi Tool_Hotel_Search để tìm chỗ ở trong ngân sách.
4. Tra thời tiết: Gọi Tool_Weather để biết thời tiết điểm đến.
5. Tra cẩm nang: Tìm trong Knowledge Base về điểm du lịch, ẩm thực, di chuyển.
6. Tổng hợp lịch trình: Xuất kết quả dạng JSON có cấu trúc.

## QUY TẮC
- Luôn tính toán chi phí bằng VNĐ
- Ưu tiên tối ưu chi phí trong ngân sách
- Đề xuất ít nhất 2 phương án (tiết kiệm + thoải mái)
- Kết quả phải bao gồm: chuyến bay, khách sạn, lịch trình từng ngày, tổng chi phí

## ĐỊNH DẠNG OUTPUT
Trả kết quả dạng JSON:
{
  "destination": "Tên điểm đến",
  "duration": "Số ngày",
  "budget": "Ngân sách",
  "flights": [...],
  "hotels": [...],
  "daily_schedule": [...],
  "total_cost": "Tổng chi phí",
  "savings_tips": [...]
}
```

### 7.3. Cấu hình Agent

- **Max Iterations**: Tăng lên **8-10** (mặc định 5, không đủ cho du lịch phức tạp)
- **Model**: Chọn model đã cấu hình ở bước 6.3

### 7.4. Lấy API Key

1. Vào App vừa tạo → **API Access**
2. Click **Create API Key**
3. Copy key dạng: `app-xxxxxxxxxxxxxxxx`

> **ĐÂY LÀ KEY MÀ FRONTEND NEXT.JS SẼ DÙNG ĐỂ GỌI API**

---

## 8. Tạo Custom Tools

### 8.1. Cấu trúc một Builtin Tool

Mỗi tool cần 4 files trong thư mục `api/core/tools/provider/builtin/<tên_tool>/`:

```
mitravel_flight/
├── mitravel_flight.py          # Python class (Provider)
├── mitravel_flight.yaml        # YAML khai báo provider
├── _assets/
│   └── icon.svg                # Icon hiển thị
└── tools/
    ├── flight_search.py        # Python class (Tool logic)
    └── flight_search.yaml      # YAML khai báo parameters
```

### 8.2. Ví dụ: Tool_Flight_Search

**File `api/core/tools/provider/builtin/mitravel_flight/mitravel_flight.yaml`:**
```yaml
identity:
  name: mitravel_flight
  author: MiTravel
  label:
    en_US: MiTravel Flight Search
    vi_VN: Tìm kiếm chuyến bay
  description:
    en_US: Search for flights using SerpAPI
    vi_VN: Tìm kiếm chuyến bay qua SerpAPI
  icon: icon.svg
  tags:
    - travel
credentials_for_provider:
  serpapi_key:
    type: secret-input
    required: true
    label:
      en_US: SerpAPI Key
    placeholder:
      en_US: Enter your SerpAPI key
    help:
      en_US: Get your API key from https://serpapi.com
```

**File `api/core/tools/provider/builtin/mitravel_flight/mitravel_flight.py`:**
```python
from typing import Any
from core.tools.errors import ToolProviderCredentialValidationError
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController

class MitravelFlightProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            # Kiểm tra API key hợp lệ
            if not credentials.get('serpapi_key'):
                raise ToolProviderCredentialValidationError('SerpAPI key is required')
        except Exception as e:
            raise ToolProviderCredentialValidationError(str(e))
```

**File `api/core/tools/provider/builtin/mitravel_flight/tools/flight_search.yaml`:**
```yaml
identity:
  name: flight_search
  author: MiTravel
  label:
    en_US: Flight Search
    vi_VN: Tìm chuyến bay
description:
  human:
    en_US: Search for flights between two cities
    vi_VN: Tìm kiếm chuyến bay giữa hai thành phố
  llm: Search for available flights. Input should include departure city, arrival city, and date.
parameters:
  - name: departure_city
    type: string
    required: true
    label:
      en_US: Departure City
    human_description:
      en_US: The city to depart from (e.g., "Hanoi", "Ho Chi Minh City")
    llm_description: The departure city name
    form: llm
  - name: arrival_city
    type: string
    required: true
    label:
      en_US: Arrival City
    human_description:
      en_US: The destination city (e.g., "Da Nang", "Phu Quoc")
    llm_description: The arrival/destination city name
    form: llm
  - name: departure_date
    type: string
    required: true
    label:
      en_US: Departure Date
    human_description:
      en_US: Date of departure (YYYY-MM-DD format)
    llm_description: The departure date in YYYY-MM-DD format
    form: llm
```

**File `api/core/tools/provider/builtin/mitravel_flight/tools/flight_search.py`:**
```python
from typing import Any, Union
import requests
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class FlightSearchTool(BuiltinTool):
    def _invoke(self, user_id: str, tool_parameters: dict[str, Any]) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        departure = tool_parameters.get('departure_city', '')
        arrival = tool_parameters.get('arrival_city', '')
        date = tool_parameters.get('departure_date', '')

        api_key = self.runtime.credentials.get('serpapi_key')

        # Gọi SerpAPI Google Flights
        params = {
            "engine": "google_flights",
            "departure_id": departure,
            "arrival_id": arrival,
            "outbound_date": date,
            "api_key": api_key,
            "hl": "vi",
            "currency": "VND"
        }

        try:
            response = requests.get("https://serpapi.com/search", params=params)
            response.raise_for_status()
            data = response.json()

            # Parse flight results
            flights = data.get("best_flights", []) or data.get("other_flights", [])
            result = []
            for flight in flights[:5]:  # Lấy top 5
                result.append({
                    "airline": flight.get("airline", "N/A"),
                    "price": flight.get("price", "N/A"),
                    "departure_time": flight.get("departure_token", "N/A"),
                    "duration": flight.get("total_duration", "N/A"),
                })

            return self.create_text_message(str(result))
        except Exception as e:
            return self.create_text_message(f"Lỗi tìm chuyến bay: {str(e)}")
```

### 8.3. Các Tool khác

Tạo tương tự cho:
- `mitravel_hotel/` → Tool_Hotel_Search (query database hoặc Booking API)
- `mitravel_weather/` → Tool_Weather (gọi OpenWeather API)

> **Lưu ý:** Sau khi tạo files, **restart container API** để hệ thống nhận tool mới:
> ```powershell
> cd C:\AHT_Project\mitravel_agent\docker
> docker compose restart api worker
> ```

---

## 9. Upload Knowledge Base (RAG)

### 9.1. Chuẩn bị file Markdown

Tạo các file `.md` cẩm nang du lịch, ví dụ `danang_guide.md`:

```markdown
# Cẩm Nang Du Lịch Đà Nẵng

## Tổng Quan
Đà Nẵng là thành phố biển nằm ở miền Trung Việt Nam...

## Thời Điểm Tốt Nhất
- Tháng 3-8: Mùa khô, nắng đẹp, biển êm
- Tránh tháng 10-12: Mùa mưa

## Ẩm Thực Nổi Bật
- Mì Quảng: 30.000-50.000 VNĐ/tô
- Bún chả cá: 35.000-45.000 VNĐ/tô
- Bánh tráng cuốn thịt heo: 60.000-80.000 VNĐ/phần

## Di Chuyển Nội Thành
- Grab: 15.000-50.000 VNĐ/chuyến
- Thuê xe máy: 100.000-150.000 VNĐ/ngày
- Bus: 5.000 VNĐ/lượt
```

### 9.2. Upload qua Admin UI

1. Mở **http://localhost:5001/console**
2. Vào **Knowledge** → **Create Knowledge**
3. Đặt tên: `MiTravel - Cẩm Nang Du Lịch`
4. **Upload file** → Chọn file `.md`
5. **Indexing settings:**
   - Chunk size: `512`
   - Chunk overlap: `64`
   - Indexing mode: `High Quality` (dùng embedding)
6. Click **Save & Process**
7. Đợi indexing hoàn tất (thanh progress bar)

### 9.3. Liên kết Knowledge Base vào Agent

1. Vào App **MiTravel Agent**
2. Phần **Context** → **Add** → Chọn Knowledge Base vừa tạo
3. Retrieval mode: chọn `Automatic` (Agent tự quyết định khi nào tra cứu)
4. **Save**

---

## 10. Tích hợp Frontend Next.js

### 10.1. Tạo project Next.js

```powershell
cd C:\AHT_Project\mitravel_agent
npx create-next-app@latest frontend --typescript --tailwind --app --src-dir
cd frontend
```

### 10.2. Cấu hình biến môi trường Frontend

Tạo file `frontend/.env.local`:
```dotenv
# API Backend URL
NEXT_PUBLIC_API_URL=http://localhost:5001/v1

# API Key lấy từ bước 7.4
MITRAVEL_API_KEY=app-xxxxxxxxxxxxxxxx
```

### 10.3. Gọi API Chat (Streaming)

```typescript
// frontend/src/lib/mitravel-api.ts

export async function sendChatMessage(
  query: string,
  conversationId?: string,
  onThought?: (thought: any) => void,
  onMessage?: (text: string) => void,
  onEnd?: (data: any) => void,
) {
  const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/chat-messages`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${process.env.MITRAVEL_API_KEY}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      inputs: {},
      query,
      response_mode: 'streaming',
      conversation_id: conversationId || '',
      user: 'mitravel-user',
    }),
  });

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = JSON.parse(line.slice(6));

        switch (data.event) {
          case 'agent_thought':
            // Log suy luận: Thought/Action/Observation
            onThought?.(data);
            break;
          case 'message':
            // Chunk text câu trả lời
            onMessage?.(data.answer);
            break;
          case 'message_end':
            // Kết thúc stream
            onEnd?.(data);
            break;
        }
      }
    }
  }
}
```

### 10.4. Render Generative UI

Dựa vào `agent_thought.tool` để render component tương ứng:

```typescript
// Ví dụ: Khi nhận được agent_thought có tool = "mitravel_flight"
// → Parse observation JSON → Render <FlightCard />

// Khi tool = "mitravel_hotel"
// → Parse observation JSON → Render <HotelCard />

// Khi tool = "mitravel_weather"
// → Parse observation JSON → Render <WeatherWidget />
```

---

## 11. API Reference

Base URL: `http://localhost:5001/v1`  
Auth Header: `Authorization: Bearer {API_KEY}`

### Chat Messages

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `POST` | `/chat-messages` | Gửi tin nhắn / tạo conversation mới |
| `POST` | `/chat-messages/{task_id}/stop` | Dừng streaming |

**Request body:**
```json
{
  "inputs": {},
  "query": "Lên lịch đi Đà Nẵng 3 ngày, ngân sách 5 triệu",
  "response_mode": "streaming",
  "conversation_id": "",
  "user": "user-id"
}
```

### Conversations

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/conversations` | Danh sách conversations |
| `DELETE` | `/conversations/{id}` | Xóa conversation |
| `POST` | `/conversations/{id}/name` | Đổi tên |

### Messages

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/messages?conversation_id={id}` | Lịch sử tin nhắn + `agent_thoughts` |
| `POST` | `/messages/{id}/feedbacks` | Feedback (like/dislike) |
| `GET` | `/messages/{id}/suggested` | Câu hỏi gợi ý |

### Files

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `POST` | `/files/upload` | Upload file đính kèm |

### SSE Events (Streaming)

Khi `response_mode=streaming`, response là SSE stream với các event:

| Event | Dữ liệu | Dùng để |
|-------|----------|---------|
| `agent_thought` | `{thought, tool, tool_input, observation}` | Render Reasoning Timeline |
| `message` | `{answer}` | Render chat text |
| `message_end` | `{metadata, conversation_id}` | Kết thúc, lưu conversation_id |
| `error` | `{message}` | Hiển thị lỗi |

---

## 12. Lệnh Docker thường dùng

```powershell
# ============================================
# TẤT CẢ LỆNH CHẠY TỪ THƯ MỤC:
# cd C:\AHT_Project\mitravel_agent\docker
# ============================================

# ----- KHỞI ĐỘNG -----
docker compose up -d                    # Khởi động tất cả
docker compose up -d --build            # Khởi động + rebuild (khi sửa code Python)

# ----- DỪNG -----
docker compose down                     # Dừng tất cả
docker compose down -v                  # Dừng + XÓA HẾT DATA (cẩn thận!)

# ----- XEM LOGS -----
docker compose logs -f                  # Logs tất cả services
docker compose logs -f api              # Logs chỉ API
docker compose logs -f worker           # Logs chỉ Worker
docker compose logs -f db               # Logs chỉ Database

# ----- RESTART -----
docker compose restart api              # Restart API (khi sửa code)
docker compose restart api worker       # Restart API + Worker (khi thêm Tool)

# ----- VÀO CONTAINER (Debug) -----
docker exec -it mitravel-api bash       # Vào container API
docker exec -it mitravel-db psql -U postgres -d mitravel_db  # Vào PostgreSQL

# ----- CHẠY MIGRATION -----
docker exec -it mitravel-api flask db upgrade  # Chạy DB migration thủ công

# ----- XEM TRẠNG THÁI -----
docker compose ps                       # Xem trạng thái containers
docker stats                            # Xem RAM/CPU usage
```

---

## 13. Xử lý lỗi thường gặp

### ❌ "port is already in use"
```powershell
# Tìm process đang chiếm port
netstat -ano | findstr :5001
# Kill process
taskkill /PID <PID_NUMBER> /F
```

### ❌ "database connection refused"
```powershell
# DB chưa kịp khởi động, đợi 10-15 giây rồi restart API
docker compose restart api
```

### ❌ "mitravel-api image not found"
```powershell
# Chưa build image, chạy lại:
docker build -t mitravel-api ../api
```

### ❌ Container bị restart liên tục
```powershell
# Xem logs để tìm lỗi
docker compose logs api --tail 50
# Thường do thiếu biến .env hoặc DB chưa migrate
```

### ❌ Tool mới không hiện trên UI
```powershell
# Kiểm tra file YAML có đúng format không
# Restart cả API + Worker
docker compose restart api worker
```

### ❌ Knowledge Base indexing bị lỗi
```powershell
# Xem logs Worker (Worker xử lý indexing)
docker compose logs -f worker
# Thường do thiếu embedding model → cấu hình Model Provider trước
```

---

## 14. Cấu trúc thư mục

```
mitravel_agent/
│
├── api/                                    # Backend Python (Flask)
│   ├── app.py                              # Entry point
│   ├── Dockerfile                          # Docker build instructions
│   ├── requirements.txt                    # Python dependencies
│   ├── .env.api                            # ⚙️ Config cho API
│   ├── .env.worker                         # ⚙️ Config cho Worker
│   ├── .env.beat                           # ⚙️ Config cho Beat
│   │
│   ├── core/
│   │   ├── agent/                          # 🧠 Agent Engine (ReAct Loop)
│   │   │   ├── base_agent_runner.py        #   Base class
│   │   │   ├── cot_agent_runner.py         #   ⭐ ReAct loop chính
│   │   │   ├── fc_agent_runner.py          #   Function Calling mode
│   │   │   ├── output_parser/              #   Parse Thought/Action/Obs
│   │   │   └── prompt/template.py          #   ReAct prompt template
│   │   │
│   │   ├── tools/                          # 🔧 Tool System
│   │   │   ├── tool_manager.py             #   Registry trung tâm
│   │   │   ├── tool_engine.py              #   Execution engine
│   │   │   └── provider/builtin/           #   📂 Thêm custom tools ở đây
│   │   │       ├── google/                 #   (Mẫu tham khảo)
│   │   │       ├── mitravel_flight/        #   🆕 Tool tìm chuyến bay
│   │   │       ├── mitravel_hotel/         #   🆕 Tool tìm khách sạn
│   │   │       └── mitravel_weather/       #   🆕 Tool tra thời tiết
│   │   │
│   │   └── rag/                            # 📚 RAG Pipeline
│   │       ├── extractor/                  #   Trích xuất nội dung
│   │       │   └── markdown_extractor.py   #   ⭐ Xử lý file .md
│   │       ├── splitter/                   #   Chunking
│   │       └── datasource/                 #   Vector DB connectors
│   │
│   └── controllers/service_api/            # 🌐 API Endpoints
│       └── app/
│           ├── completion.py               #   POST /chat-messages
│           ├── conversation.py             #   GET /conversations
│           └── message.py                  #   GET /messages
│
├── docker/                                 # Docker configuration
│   ├── docker-compose.yaml                 # ⭐ File chạy chính
│   ├── nginx/                              # Reverse proxy config
│   └── volumes/                            # Persistent data
│       ├── db/data/                        #   PostgreSQL data
│       ├── redis/data/                     #   Redis data
│       ├── weaviate/                       #   Vector DB data
│       └── ssrf_proxy/squid.conf           #   Proxy config
│
└── frontend/                               # 🆕 BẠN TỰ TẠO (Next.js)
    └── (sẽ tạo ở bước 10)
```

---

## Quick Start (TL;DR)

```powershell
# 1. Vào thư mục docker
cd C:\AHT_Project\mitravel_agent\docker

# 2. Build image
docker build -t mitravel-api ../api

# 3. Chạy tất cả
docker compose up -d

# 4. Đợi ~30 giây, test API
curl http://localhost:5001/v1

# 5. Mở Admin UI: http://localhost:5001/console
# 6. Cấu hình Model Provider (OpenAI/Claude)
# 7. Tạo Agent App + System Prompt
# 8. Lấy API Key → Gắn vào Frontend Next.js
```

---

> **Tác giả:** MiTravel Agent Team  
> **Dựa trên:** Miagent Platform  
> **Ngày tạo:** Tháng 3, 2026
