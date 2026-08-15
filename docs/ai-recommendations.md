# AI-Ready Recommendation Layer

FitAI uses a deterministic Recommendation Engine V2 as the authoritative ranking system. An optional AI layer enriches top candidate products with structured natural-language insights.

## Architecture

```
API
 ↓
Recommendation Service
 ↓
Recommendation V2 (profile + behavior scoring)
 ↓
Top candidate products
 ↓
AI Service (optional)
 ↓
AI Provider
 ↓
Structured AI insights
 ↓
Response
```

Fallback path when AI is disabled or unavailable:

```
AI unavailable
 ↓
Recommendation V2
 ↓
Response
```

## Deterministic Scoring Remains Authoritative

The AI layer does **not** change product ranking or final scores.

- V1 profile scoring remains intact
- V2 behavioral scoring remains intact
- Final score formula remains:
  - `final_score = (V1_score × 0.70) + (behavior_score × 0.30)`

AI only adds optional `ai_insight` fields to the response.

## AI Provider Abstraction

Providers implement:

- `analyze_recommendations(request: AIAnalysisRequest) -> AIAnalysisResponse`

Current providers:

- `mock` — deterministic development/testing provider
- `openai` — OpenAI-compatible chat completions provider
- no-op fallback when AI is disabled or misconfigured

The recommendation service is not coupled to a specific vendor.

## Candidate Generation

V2 scores active products and sorts them deterministically.

Only the top `AI_CANDIDATE_LIMIT` candidates are sent to the AI provider in a single batch request.

The API still returns the requested `limit` results from V2 ranking.

## AI Responsibilities

The AI may:

- explain product relevance
- describe style compatibility
- provide short recommendation notes

The AI must not:

- invent product facts
- change ranking scores
- claim unsupported behavioral history

## Environment Variables

```env
AI_ENABLED=false
AI_PROVIDER=
AI_MODEL=
AI_API_KEY=
AI_BASE_URL=https://api.openai.com/v1
AI_CANDIDATE_LIMIT=20
AI_TIMEOUT_SECONDS=30
```

Notes:

- `AI_ENABLED=false` by default
- No API key is required for normal operation
- `AI_API_KEY` must only be set via environment variables, never in source code

## Security Considerations

The AI request context excludes:

- passwords and password hashes
- JWT tokens
- secret keys
- unnecessary personal data

Only fashion-relevant preference and behavioral summaries are sent.

Secrets are not logged.

## Cost Control

- One AI request per recommendation response
- Only top `AI_CANDIDATE_LIMIT` candidates are analyzed
- No per-product, per-view, or per-interaction AI calls

## Failure Handling

If AI is disabled, misconfigured, times out, or returns invalid output:

- the recommendation endpoint still succeeds
- V2 results are returned
- `ai_insight` is omitted

AI is an enhancement, not a dependency.
