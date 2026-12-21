# INTEGRATIONS.md — Connector & Provider Capability Matrix

| Connector / Provider | Status | Read/Write | Auth Required | Zero-Cost Status | Notes |
|---------------------|--------|------------|---------------|------------------|-------|
| Gemini Live (Native Audio) | Unauthenticated | Pending | `GEMINI_API_KEY` | Free tier subject to quota verification | Primary voice target; not yet configured |
| OpenAI / Anthropic | Unauthenticated | Pending | API key | No (paid API) | Disabled under INR 0 limit |
| Gmail | Unauthenticated | None | OAuth 2.0 | Yes (Google API quota) | Connector stub reports honest unauthenticated state |
| Google Calendar | Unauthenticated | None | OAuth 2.0 | Yes (Google API quota) | Pending OAuth |
| Google Drive | Unauthenticated | None | OAuth 2.0 | Yes (Google API quota) | Pending OAuth |
| Google Sheets | Unauthenticated | None | OAuth 2.0 | Yes (Google API quota) | Pending OAuth |
| YouTube / Studio | Unauthenticated | None | OAuth 2.0 | Yes (Google API quota) | Pending OAuth |
| vidIQ | Unauthenticated | None | API/MCP check | Unknown | Subscription != unrestricted API access |
| GitHub | Unauthenticated | None | `GITHUB_TOKEN` | Yes | Local git CLI available |
| Local Ollama | Unavailable | None | None | Yes | `ollama` not installed on this host |
| Local Web Speech / Audio | Available in browser/WebView2 | Local | None | Yes | Fallback / procedural sound cues |
