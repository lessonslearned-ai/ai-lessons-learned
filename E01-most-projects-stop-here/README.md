# Support assistant

Demo for Episode 1. It finds the right shop policy, asks a model, checks the answer, and passes anything uncertain to a person. The shop and its policies are invented.

## Run without a model

    python evaluate.py

## Run with a model

By default the app uses the local llama-server at `http://127.0.0.1:8080/v1/` with the model `qwen4`, so no setup is needed beyond:

    pip install openai
    python app.py "How long does standard shipping take?"
    python evaluate.py --model

Any other server with an OpenAI-compatible chat API works too; override the defaults:

    export LLM_BASE_URL="http://localhost:11434/v1/"   # example: Ollama on your machine
    export LLM_API_KEY="ollama"                        # use your provider's key for a hosted model
    export LLM_MODEL="your-model-name"

On Windows PowerShell, use `$env:LLM_MODEL = "your-model-name"` instead of `export`.

Each request adds a line to `log.jsonl`. It contains the customer's question, so don't publish it.
