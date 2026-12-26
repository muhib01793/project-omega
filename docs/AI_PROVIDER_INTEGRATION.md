# AI Provider Integration — PROJECT Ω

All AI calls go through abstract interfaces in `backend/app/providers/base.py`:
- `ChatModelProvider`
- `VisionProvider`
- `EmbeddingProvider`
- `SpeechProvider` (interface reserved; `Planned`)
- `ToolProvider`

Application code never imports vendor SDKs directly; adapters communicate over `httpx` with timeouts, bounded retries (429/5xx), secret-redacted error messages, and normalized token usage metadata.

## Supported Providers
| Provider | Env vars required | Status | Capabilities |
| --- | --- | --- | --- |
| Google Gemini | `LLM_PROVIDER=gemini`, `GEMINI_API_KEY` | `Implemented` | Chat, Vision, Embeddings |
| OpenAI-compatible | `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, optional `OPENAI_BASE_URL` | `Implemented` | Chat, Vision, Embeddings |
| Ollama (local) | `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | `Experimental` | Chat, Embeddings |
| Offline Test Adapter | `ALLOW_DEMO_PROVIDER=true` | `Experimental` (Not an LLM) | Extractive RAG testing only |
| Local Lexical Hash | `EMBEDDING_PROVIDER=local-hash` | `Experimental` | 384-dim offline embeddings |

When no provider is configured and `ALLOW_DEMO_PROVIDER=false`, `POST /api/v1/chat/completions` returns HTTP `503` with clear setup guidance rather than fabricating an AI response.
