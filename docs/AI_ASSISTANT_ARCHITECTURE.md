# Local assistant architecture

The installed model was verified as `qwen3.5:9b`. The service checks the configured tag against Ollama before each conversation turn.

Qwen selects from typed business tools. The backend validates arguments and executes deterministic services. Tool results contain dataset version, snapshot date, source identifiers where applicable, calculation basis and uncertainty. Answers are built from verified tool summaries. The model cannot execute SQL or create purchase orders.

Conversations and evidence are persisted in the assistant schema. A scenario tool prepares a request for the user to run separately. If Ollama or its configured model is unavailable, chat returns 503. The local verification script exercises a real inventory tool call.
