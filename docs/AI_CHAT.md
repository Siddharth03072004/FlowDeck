# AI Chat Structured Response

The signed-in chat endpoint is `POST /api/ai/chat`.

## Request

```json
{
  "message": "Move the roadmap card to Review",
  "history": [
    { "role": "user", "content": "What should I work on next?" },
    { "role": "assistant", "content": "Check the Discovery cards." }
  ]
}
```

`history` is active browser-session state only and is never written to PostgreSQL. The backend loads the authenticated user's current board and includes that board snapshot, history, and new message in the provider context.

## Provider and API response

The provider must return exactly one JSON object:

```json
{
  "reply": "I moved the card.",
  "operations": [
    {
      "action": "move",
      "cardId": "card-1",
      "columnId": "col-review"
    }
  ]
}
```

Supported operations:

- `create`: `columnId`, `title`, optional `details`
- `edit`: `cardId`, optional `title`, optional `details`; at least one must be supplied
- `move`: `cardId`, `columnId`, optional zero-based `position`; omitted `position` appends to the target column

The API response is:

```json
{
  "reply": "I moved the card.",
  "operations": [],
  "board": {}
}
```

`board` is the current `BoardData` shape. AI operations cannot add, remove, rename, or reorder columns. Invalid cards, columns, or operation payloads are rejected. Valid operations apply in one database transaction.
