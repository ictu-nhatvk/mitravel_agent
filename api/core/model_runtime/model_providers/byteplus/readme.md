## How to skip SSL verification

```python   
# Just uncomment http_client in llm/llm.py line 65 and line 305
client = OpenAI(
    api_key=credentials['openai_api_key'],
    base_url=credentials['openai_api_base'],
    timeout=Timeout(315.0, read=300.0, write=10.0, connect=5.0),
    max_retries=1,
    # http_client=httpx.Client(verify=False)
)
```

## version 0.0.1
## Author: BytePlus
## Email: wenjie.w@byteplus.com