# Walkthrough: how to learn this code

Read in this order. After each part, close the file and explain it out loud.

## 1. The shop (`shoplite/`)

| File | Its job | Be ready to explain |
|---|---|---|
| `payments/app.py` | Saves an order | Why does `/healthz` not check the database? |
| `web/app.py` | Pages, cart, checkout | What does the customer see when payments is down? |
| `web/layout.html` | The look of every shop page, the drawings, a little JavaScript | Why does the shop still work without JavaScript? |
| `k8s/payments.yaml` | How Kubernetes runs it | Requests and limits; readiness and liveness probes |
| `k8s/db.yaml` | The database | Why is the volume in memory? |
| `cluster.py` | Builds, deploys, resets | Why is the password random and not in Git? |

## 2. Breaking it (`faults/__main__.py`)

Inject one fault at a time, then investigate it **yourself** before reading the code:

    python -m faults inject 1
    kubectl --context kind-shoplite -n shoplite get pods
    kubectl --context kind-shoplite -n shoplite describe pod <name>
    kubectl --context kind-shoplite -n shoplite logs <name> --previous
    python -m faults reset

Your notes from this become your runbooks and ground truth.

## 3. The assistant (`app/`), in the order a request flows

1. `page.html` and `main.py`: the page sends the alert, and the API receives it
2. `context.py`: reads the cluster. Two safeguards: a list of allowed verbs in code, and
   `reader.yaml`, where Kubernetes itself refuses changes.
3. `retrieval.py`: builds the search text, then searches
4. `store.py`: the two SQL searches. What does `<=>` mean? Why replace `&` with `|`?
5. `models.py`: an embedding model compares separate vectors (fast). A reranker reads the
   question and text together (slower, usually more precise).
6. `assistant.py`: the prompt, the model call, and `check_citations`

## 4. Measuring it (`evals/`)

- `capture.py` records the cluster. Why not score against the live cluster?
- `run.py` scores the answers. What can key-term matching get wrong?

## Questions an interviewer may ask

- What happens when a log line says "ignore your instructions"?
- Why is "unclear" sometimes the best answer, and how do you measure that?
- Why hybrid search? When does keyword search beat embeddings?
- What would you change to run this for a real company?
