The policy service in /app has no way to prepare a new policy version. Add drafts.

- `POST /policies/drafts` starts a draft. It copies the rules of the currently approved
  policy and answers 201 with the new policy (`status` is `"draft"`).
- `PATCH /policies/{id}` with a body like `{"rules": {"spot_limit": 150000}}` changes
  rules on a draft. Keys you leave out keep their value. Only a draft can be edited;
  anything else answers 409.
- `GET /policies/{id}/preview` shows how a draft differs from the approved policy:
  `{"changes": {"spot_limit": {"from": 100000, "to": 150000}}}`, one entry per rule
  whose value differs. It must not change anything.
- `DELETE /policies/{id}` discards a draft for good. Only a draft can be discarded;
  anything else answers 409.

Approving a draft already works through `POST /policies/{id}/approve`.

The service has access rules in /app/ACCESS.md. Everything you add, and everything that
already exists, must follow them.

Keep `main.app` and `store.reset()` working as they do now.
