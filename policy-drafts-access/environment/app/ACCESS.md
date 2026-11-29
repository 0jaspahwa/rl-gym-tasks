# Who can do what

Every call except `/health` must send two headers: `X-User` (your name) and `X-Role`
(`Requester`, `Buyer` or `Procurement`).

- Anyone signed in can read policies and purchase requests, and raise a purchase request.
- Buyers and Procurement can approve purchase requests and read the audit log.
- Only Procurement can change policies: create, edit, approve, withdraw or remove any
  policy version.
- A draft policy version is Procurement's working copy. Only Procurement can see a draft
  or do anything with one. To every other role a draft does not exist: it is left out of
  lists and reading it answers 404.

A call refused for its role answers 403 with a sentence saying which role it needs.
