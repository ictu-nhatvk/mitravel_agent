# Tong hop ENV - MiTravel Agent

Tai lieu nay gom tat ca bien moi truong (ENV) dang duoc dung trong du an, lay tu:
- .env.api
- .env.worker
- .env.beat
- Dockerfile
- docker/docker-compose.yaml

Muc dich: de ban xem nhanh he thong can gi, bien nao dung cho service nao, va tranh thieu bien khi deploy.

## 1) ENV cho API (nguon: api/.env.api)

### Khoi dong va log
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| MODE | api | Chon che do chay API server Flask. |
| LOG_LEVEL | INFO | Muc do log. |

### Bao mat
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| SECRET_KEY | mitravel-sk-... | Khoa ky/xac thuc noi bo cua app. |
| INIT_PASSWORD | MiTravel@2024 | Mat khau admin khoi tao lan dau. |

### URL he thong
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| CONSOLE_WEB_URL | http://localhost:3000 | URL giao dien quan tri. |
| CONSOLE_API_URL | http://localhost:5001 | URL API cho console. |
| SERVICE_API_URL | http://localhost:5001 | API endpoint ma frontend goi vao. |
| APP_WEB_URL | http://localhost:3000 | URL frontend app. |
| FILES_URL | http://localhost:5001 | URL truy cap file upload. |
| FILES_ACCESS_TIMEOUT | 300 | Thoi gian het han truy cap file (giay). |

### Migration
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| MIGRATION_ENABLED | true | Tu dong chay migrate DB khi startup. |

### PostgreSQL
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| DB_USERNAME | postgres | User ket noi PostgreSQL. |
| DB_PASSWORD | mitravel2024 | Mat khau DB. |
| DB_HOST | db | Host PostgreSQL (ten service Docker). |
| DB_PORT | 5432 | Cong PostgreSQL. |
| DB_DATABASE | mitravel_db | Ten database chinh. |

### Redis
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| REDIS_HOST | redis | Host Redis. |
| REDIS_PORT | 6379 | Cong Redis. |
| REDIS_USERNAME | (rong) | User Redis (neu co). |
| REDIS_PASSWORD | mitravel2024 | Mat khau Redis. |
| REDIS_USE_SSL | false | Bat/tat SSL khi ket noi Redis. |
| REDIS_DB | 0 | Redis DB index mac dinh. |

### Celery
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| CELERY_BROKER_URL | redis://:...@redis:6379/1 | Broker queue cho task nen. |

### CORS
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| WEB_API_CORS_ALLOW_ORIGINS | * | Domain duoc phep goi Web API. |
| CONSOLE_CORS_ALLOW_ORIGINS | * | Domain duoc phep goi Console API. |

### Luu tru file
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| STORAGE_TYPE | local | Kieu luu file (local/cloud). |
| STORAGE_LOCAL_PATH | storage | Thu muc luu file local. |

### Vector DB / RAG
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| VECTOR_STORE | weaviate | Chon he vector database. |
| WEAVIATE_ENDPOINT | http://weaviate:8080 | Endpoint Weaviate. |
| WEAVIATE_API_KEY | MiTravelWeaviateKey2024 | API key truy cap Weaviate. |

### Sandbox va gioi han code
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| CODE_EXECUTION_ENDPOINT | http://sandbox:8194 | Endpoint chay code sandbox. |
| CODE_EXECUTION_API_KEY | dify-sandbox | API key sandbox. |
| CODE_MAX_NUMBER | 9223372036854775807 | Gioi han so lon nhat khi chay code. |
| CODE_MIN_NUMBER | -9223372036854775808 | Gioi han so nho nhat khi chay code. |
| CODE_MAX_STRING_LENGTH | 80000 | Gioi han do dai chuoi. |
| TEMPLATE_TRANSFORM_MAX_LENGTH | 80000 | Gioi han do dai transform template. |
| CODE_MAX_STRING_ARRAY_LENGTH | 30 | Gioi han so phan tu mang chuoi. |
| CODE_MAX_OBJECT_ARRAY_LENGTH | 30 | Gioi han so phan tu mang object. |
| CODE_MAX_NUMBER_ARRAY_LENGTH | 1000 | Gioi han so phan tu mang so. |

### SSRF proxy va HTTP timeout
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| SSRF_PROXY_HTTP_URL | http://ssrf_proxy:3128 | Proxy HTTP de giam rui ro SSRF. |
| SSRF_PROXY_HTTPS_URL | http://ssrf_proxy:3128 | Proxy HTTPS de giam rui ro SSRF. |
| INDEXING_MAX_SEGMENTATION_TOKENS_LENGTH | 1000 | Gioi han token khi cat doan indexing. |
| HTTP_REQUEST_MAX_CONNECT_TIMEOUT | 300 | Timeout ket noi HTTP (giay). |
| HTTP_REQUEST_MAX_READ_TIMEOUT | 600 | Timeout doc du lieu HTTP (giay). |
| HTTP_REQUEST_MAX_WRITE_TIMEOUT | 600 | Timeout ghi du lieu HTTP (giay). |

## 2) ENV cho Worker (nguon: api/.env.worker)

Worker dung de xu ly task nen (indexing, file processing, email...).

| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| MODE | worker | Chay process worker thay vi API. |
| LOG_LEVEL | INFO | Muc log worker. |
| SECRET_KEY | mitravel-sk-... | Giong API de dong bo xac thuc. |
| DB_USERNAME / DB_PASSWORD / DB_HOST / DB_PORT / DB_DATABASE | postgres / ... | Ket noi cung DB voi API. |
| REDIS_HOST / REDIS_PORT / REDIS_USERNAME / REDIS_PASSWORD / REDIS_DB / REDIS_USE_SSL | redis / ... | Ket noi Redis cho queue va cache. |
| CELERY_BROKER_URL | redis://:...@redis:6379/1 | Nhan task tu broker. |
| STORAGE_TYPE / STORAGE_LOCAL_PATH | local / storage | Truy cap luu tru file. |
| VECTOR_STORE / WEAVIATE_ENDPOINT / WEAVIATE_API_KEY | weaviate / ... | Index/truy van vector. |
| CODE_EXECUTION_ENDPOINT / CODE_EXECUTION_API_KEY | http://sandbox:8194 / ... | Goi sandbox khi can thuc thi code. |
| SSRF_PROXY_HTTP_URL / SSRF_PROXY_HTTPS_URL | http://ssrf_proxy:3128 | Bao mat outbound request. |
| INDEXING_MAX_SEGMENTATION_TOKENS_LENGTH | 1000 | Gioi han token indexing. |

## 3) ENV cho Beat Scheduler (nguon: api/.env.beat)

Beat dung de lap lich task dinh ky cho Celery.

| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| MODE | beat | Chay scheduler (khong xu ly task truc tiep). |
| LOG_LEVEL | INFO | Muc log cua scheduler. |
| SECRET_KEY | mitravel-sk-... | Dong bo bao mat voi API/Worker. |
| DB_USERNAME / DB_PASSWORD / DB_HOST / DB_PORT / DB_DATABASE | postgres / ... | Truy cap DB khi can metadata task. |
| REDIS_HOST / REDIS_PORT / REDIS_USERNAME / REDIS_PASSWORD / REDIS_DB / REDIS_USE_SSL | redis / ... | Ket noi queue Redis. |
| CELERY_BROKER_URL | redis://:...@redis:6379/1 | Day lich task vao broker. |

## 4) ENV mac dinh trong Dockerfile (nguon: api/Dockerfile)

Day la bien mac dinh trong image, co the bi ghi de boi env_file.

| Bien | Gia tri mac dinh | De lam gi |
|---|---|---|
| FLASK_APP | app.py | Entry file cho Flask. |
| EDITION | SELF_HOSTED | Che do phien ban tu host. |
| DEPLOY_ENV | PRODUCTION | Danh dau moi truong deploy. |
| CONSOLE_API_URL | http://127.0.0.1:5001 | URL API console mac dinh trong container. |
| CONSOLE_WEB_URL | http://127.0.0.1:3000 | URL web console mac dinh. |
| SERVICE_API_URL | http://127.0.0.1:5001 | URL service API mac dinh. |
| APP_WEB_URL | http://127.0.0.1:3000 | URL app web mac dinh. |
| TZ | UTC | Mui gio trong container. |
| COMMIT_SHA | (build arg) | Luu hash commit de trace phien ban. |

## 5) ENV trong docker-compose cho ha tang (nguon: docker/docker-compose.yaml)

### Service db
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| POSTGRES_USER | postgres | User PostgreSQL. |
| POSTGRES_PASSWORD | mitravel2024 | Mat khau PostgreSQL. |
| POSTGRES_DB | mitravel_db | Ten DB khoi tao. |
| PGDATA | /var/lib/postgresql/data/pgdata | Thu muc data cua Postgres. |

### Service weaviate
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| QUERY_DEFAULTS_LIMIT | 25 | So ket qua query mac dinh. |
| AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED | false | Tat truy cap an danh. |
| PERSISTENCE_DATA_PATH | /var/lib/weaviate | Thu muc luu du lieu. |
| DEFAULT_VECTORIZER_MODULE | none | Khong dung vectorizer noi bo. |
| CLUSTER_HOSTNAME | node1 | Ten node cluster. |
| AUTHENTICATION_APIKEY_ENABLED | true | Bat xac thuc API key. |
| AUTHENTICATION_APIKEY_ALLOWED_KEYS | MiTravelWeaviateKey2024 | Danh sach API key hop le. |
| AUTHENTICATION_APIKEY_USERS | mitravel@local | User map voi API key. |
| AUTHORIZATION_ADMINLIST_ENABLED | true | Bat admin list authorization. |
| AUTHORIZATION_ADMINLIST_USERS | mitravel@local | User admin duoc cap quyen. |

### Service sandbox
| Bien | Gia tri hien tai | De lam gi |
|---|---|---|
| API_KEY | dify-sandbox | Khoa API sandbox. |
| GIN_MODE | release | Chay mode production cho sandbox. |
| WORKER_TIMEOUT | 15 | Timeout worker sandbox. |
| ENABLE_NETWORK | true | Cho phep sandbox ra network (qua proxy). |
| HTTP_PROXY | http://ssrf_proxy:3128 | Proxy HTTP bat buoc cho sandbox. |
| HTTPS_PROXY | http://ssrf_proxy:3128 | Proxy HTTPS bat buoc cho sandbox. |
| SANDBOX_PORT | 8194 | Cong noi bo sandbox. |

## 6) Tom tat nhanh: ENV de lam gi?

- Cau hinh cach app khoi dong (API/Worker/Beat), muc log, va migration.
- Ket noi cac he thong nen: PostgreSQL, Redis, Weaviate, Sandbox, SSRF proxy.
- Cau hinh bao mat: secret key, api key, cors, thong so gioi han khi thuc thi code.
- Dong bo URL giua backend va frontend de app hoat dong dung endpoint.
- Ho tro van hanh/deploy: timezone, deploy env, commit sha de trace version.

## 7) Luu y bao mat

File nay dang chua gia tri that (secret/password/api key). Neu day len remote repo, nen:
- doi tat ca key/password,
- tach ban tai lieu mo ta (khong chua gia tri that),
- va chi giu gia tri that trong secret manager hoac .env local.